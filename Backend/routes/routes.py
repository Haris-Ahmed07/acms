"""
API Routes Module

This module defines all the API endpoints for the FYP Backend.
It handles incoming HTTP requests, processes the data, and returns
appropriate responses. The routes include data reception, token management,
and a test endpoint.
"""

import logging
import math
from datetime import datetime, timezone

from flask import Blueprint, g, request, jsonify

# Import application components
from data.data_model import Data
from firestore_service.firestore_service import (
    get_username_by_user_id,
    send_data_to_firestore,
    username_exists,
)
from utils.auth_tokens import require_auth
from utils.detectors import detect
from utils.notifier import send_notification
from firebase.firebase_config import get_db

logger = logging.getLogger(__name__)

# Initialize Flask Blueprint
routes = Blueprint('routes', __name__)

MIN_HEART_RATE_BPM = 0
MAX_HEART_RATE_BPM = 300
MAX_FCM_TOKEN_LENGTH = 4096
INTERNAL_ERROR_MESSAGE = "Internal server error"
FORBIDDEN_MESSAGE = "Token does not match this user"


def _is_finite_number(value):
    """True for a finite int or float. Booleans are not numbers here."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _parse_accelerometer(raw):
    """Returns [x, y, z] from a list of 3 or an {x, y, z} object, or None if it is invalid."""
    if isinstance(raw, dict):
        raw = [raw.get('x'), raw.get('y'), raw.get('z')]
    if not isinstance(raw, list) or len(raw) != 3 or not all(_is_finite_number(v) for v in raw):
        return None
    return list(raw)


@routes.route('/receive', methods=['POST'])
@require_auth
def receive_data():
    """
    Endpoint to receive and process sensor data.
    
    This endpoint accepts POST requests with JSON payload containing sensor data,
    validates the input, stores it in Firestore, and checks for hyper conditions.
    
    Needs the header "Authorization: Bearer <token>" from /auth/login. The token must
    belong to the user that userId maps to.

    Expected JSON payload:
    {
        "userId": "string",
        "heartRate": number (0-300),
        "accelerometer": [x, y, z] in g, or {"x": number, "y": number, "z": number}
    }
    
    Returns:
        201 with the document ID on success, 400 for bad input, 401 for a missing or bad
        token, 403 for another user's token, 404 for an unknown userId and 500 for a server error.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "No data provided"}), 400

    for field in ('userId', 'heartRate', 'accelerometer'):
        if field not in data:
            return jsonify({"error": f"Missing required field: {field}"}), 400

    user_id = data['userId']
    heart_rate = data['heartRate']
    if not isinstance(user_id, str) or not user_id.strip():
        return jsonify({"error": "userId must be a non-empty string"}), 400
    if not _is_finite_number(heart_rate) or not MIN_HEART_RATE_BPM <= heart_rate <= MAX_HEART_RATE_BPM:
        return jsonify({
            "error": f"heartRate must be a number from {MIN_HEART_RATE_BPM} to {MAX_HEART_RATE_BPM}"
        }), 400
    accelerometer = _parse_accelerometer(data['accelerometer'])
    if accelerometer is None:
        return jsonify({"error": "accelerometer must be an object or list with numeric x, y, z"}), 400

    try:
        username = get_username_by_user_id(user_id)
        if not username:
            return jsonify({"error": "Unknown userId"}), 404
        if username != g.auth_username:
            return jsonify({"error": FORBIDDEN_MESSAGE}), 403

        data_obj = Data(
            userId=user_id,
            heartRate=heart_rate,
            accelerometer=accelerometer,
            timestamp=datetime.now(timezone.utc).isoformat()
        )

        # Persist data to Firestore
        document_id = send_data_to_firestore(data_obj, username)

        # Check for a hyperactive / meltdown condition (threshold or LSTM, see DETECTION_MODE)
        result = detect(data_obj.userId, data_obj.heartRate, data_obj.accelerometer)
        if result.is_hyper:
            send_notification(data_obj)

        return jsonify({
            "success": True,
            "message": "Data received successfully",
            "documentId": document_id
        }), 201

    except Exception:
        logger.exception("Error in /receive endpoint")
        return jsonify({"error": INTERNAL_ERROR_MESSAGE}), 500

@routes.route('/save_fcm_token', methods=['POST'])
@require_auth
def save_token():
    """
    Endpoint to save Firebase Cloud Messaging (FCM) tokens for push notifications.
    
    Needs the header "Authorization: Bearer <token>". The token must belong to username.

    Expected JSON payload:
    {
        "username": "string",
        "token": "string"
    }
    
    Returns:
        200 on success, 400 for bad input, 401 for a missing or bad token, 403 for
        another user's token, 404 for an unknown username and 500 for a server error.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {'status': 'error', 'message': 'No data provided'}, 400
    username = data.get('username')
    token = data.get('token')
    if not isinstance(username, str) or not username.strip():
        return {'status': 'error', 'message': 'username must be a non-empty string'}, 400
    if not isinstance(token, str) or not token.strip() or len(token) > MAX_FCM_TOKEN_LENGTH:
        return {'status': 'error', 'message': 'token must be a non-empty string'}, 400

    if username != g.auth_username:
        return {'status': 'error', 'message': FORBIDDEN_MESSAGE}, 403

    try:
        if not username_exists(username):
            return {'status': 'error', 'message': 'Unknown username'}, 404

        # Save the FCM token to Firestore
        get_db().collection('fcm_tokens').document(username).set({'token': token})
        return {'status': 'success', 'message': 'FCM token saved successfully'}, 200
    except Exception:
        logger.exception("Error saving FCM token")
        return {'status': 'error', 'message': INTERNAL_ERROR_MESSAGE}, 500

@routes.route('/test', methods=['GET'])
def testing_api():
    """
    Test endpoint to verify the API is running.
    
    Returns:
        A sample JSON response with test data.
    """
    response = {
        "message": "This is a test API endpoint",
        "status": "success",
        "data": {
            "userId": "testUser123",
            "heartRate": 75,
            "accelerometer": [1.2, 0.3, 0.5],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "description": "This is sample test data. The API is functioning correctly."
        }
    }
    
    return jsonify(response), 200
