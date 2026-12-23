"""
Notification Module

This module handles the generation and sending of push notifications
through Firebase Cloud Messaging (FCM). It processes sensor data and
sends alerts when abnormal conditions are detected.
"""

import json
import math
import os
import threading
import time
from firebase_admin import messaging, firestore
from firestore_service.firestore_service import get_username_by_user_id

DEFAULT_ALERT_COOLDOWN_SECONDS = 120
ALERT_TITLE = "⚠️ High Heart Rate Detected"


def _read_cooldown_seconds():
    """Read ALERT_COOLDOWN_SECONDS from the environment; a bad value keeps the default."""
    raw = os.getenv("ALERT_COOLDOWN_SECONDS")
    if raw is None or not raw.strip():
        return DEFAULT_ALERT_COOLDOWN_SECONDS
    try:
        value = int(raw)
    except ValueError:
        value = -1
    if value < 0:
        print(f"Invalid ALERT_COOLDOWN_SECONDS={raw!r}, using {DEFAULT_ALERT_COOLDOWN_SECONDS}")
        return DEFAULT_ALERT_COOLDOWN_SECONDS
    return value


# One push per episode: readings arrive every second, so without this the caregiver gets a flood
ALERT_COOLDOWN_SECONDS = _read_cooldown_seconds()
_last_alert_at = {}
_last_history_at = {}
_alert_lock = threading.Lock()


def _claim_alert_slot(user_id):
    """Return True if this user may be alerted now, and record the time if so."""
    now = time.monotonic()
    with _alert_lock:
        last = _last_alert_at.get(user_id)
        if last is not None and now - last < ALERT_COOLDOWN_SECONDS:
            return False
        _last_alert_at[user_id] = now
        return True


def _release_alert_slot(user_id):
    """Undo a claim when sending failed, so the next reading can retry."""
    with _alert_lock:
        _last_alert_at.pop(user_id, None)


def calculate_movement_magnitude(accelerometer_data):
    """
    Calculate the magnitude of movement from accelerometer data.
    
    This function computes the Euclidean norm of the accelerometer vector
    to determine the intensity of movement.
    
    Args:
        accelerometer_data (dict or str): A dictionary or JSON string containing
                                        'x', 'y', 'z' values representing
                                        acceleration in three dimensions.
    
    Returns:
        float: The magnitude of the accelerometer vector, rounded to 2 decimal places.
              Returns 0 if there's an error in calculation.
    """
    try:
        # Convert string to dict/list if necessary
        if isinstance(accelerometer_data, str):
            accelerometer_data = json.loads(accelerometer_data)

        # The watch sends [x, y, z]; older clients send {x, y, z}
        if isinstance(accelerometer_data, dict):
            x = float(accelerometer_data.get('x', 0))
            y = float(accelerometer_data.get('y', 0))
            z = float(accelerometer_data.get('z', 0))
        elif isinstance(accelerometer_data, (list, tuple)) and len(accelerometer_data) >= 3:
            x, y, z = (float(v) for v in accelerometer_data[:3])
        else:
            return 0

        # Calculate Euclidean norm: sqrt(x^2 + y^2 + z^2)
        magnitude = math.sqrt(x**2 + y**2 + z**2)
        return round(magnitude, 2)
    except (ValueError, TypeError, json.JSONDecodeError) as e:
        print(f"Error calculating movement magnitude: {e}")
        return 0


def send_notification(data_obj):
    """
    Send a notification to the user's device when abnormal conditions are detected.
    
    This function:
    1. Retrieves the user's FCM token using their user ID
    2. Calculates movement magnitude from accelerometer data
    3. Sends a push notification with the alert details
    
    Args:
        data_obj: An object containing sensor data with the following attributes:
                 - userId (str): The ID of the user
                 - heartRate (float): The user's current heart rate in BPM
                 - accelerometer: The accelerometer data (dict or str)
    
    Returns:
        bool: True if the notification was sent successfully, False otherwise.
    """
    if not _claim_alert_slot(data_obj.userId):
        return False
    sent = _send_alert(data_obj)
    if not sent:
        _release_alert_slot(data_obj.userId)
    return sent


def _claim_history_slot(user_id):
    """Return True if this user's alert is not in the history yet for the current cooldown window.

    A failed push is retried on the next reading. This stops each retry from adding a copy.
    """
    now = time.monotonic()
    with _alert_lock:
        last = _last_history_at.get(user_id)
        if last is not None and now - last < ALERT_COOLDOWN_SECONDS:
            return False
        _last_history_at[user_id] = now
        return True


def _release_history_slot(user_id):
    """Undo a claim when the write failed, so the next retry can write it again."""
    with _alert_lock:
        _last_history_at.pop(user_id, None)


def _save_alert_history(db, username, data_obj, body):
    """Write the alert to `{username}_alerts` for the Notifications screen.

    The field names match the app's FirestoreNotification class. A failure here is logged
    only: it must not stop the push.
    """
    if not _claim_history_slot(data_obj.userId):
        return
    try:
        db.collection(f"{username}_alerts").add({
            'title': ALERT_TITLE,
            'body': body,
            'timestamp': int(time.time() * 1000),
            'unread': True,
            'heartRate': str(data_obj.heartRate),
            'accelerometer': '',
            'serverTimestamp': firestore.SERVER_TIMESTAMP,
            'userId': data_obj.userId,
        })
    except Exception as e:
        _release_history_slot(data_obj.userId)
        print(f"❌ Failed to save alert history for {username}: {type(e).__name__}")


def _send_alert(data_obj):
    """Record the alert, then look up the caregiver's FCM token and push it. True on push success."""
    try:
        # Initialize Firestore client
        db = firestore.client()

        # Step 1: Get username from user ID
        username = get_username_by_user_id(data_obj.userId)
        if not username:
            print(f"⚠️ Could not retrieve username for userId: {data_obj.userId}")
            return False

        # Step 2: Record the alert first, so a detected alert is kept even if the push fails
        movement_magnitude = calculate_movement_magnitude(data_obj.accelerometer)
        body = (f"Patient heart rate is {data_obj.heartRate} BPM. "
                f"Movement magnitude: {movement_magnitude:.2f}")
        _save_alert_history(db, username, data_obj, body)

        # Step 3: Retrieve FCM token for the user
        token_doc = db.collection("fcm_tokens").document(username).get()
        if not token_doc.exists:
            print(f"⚠️ No FCM token found for username: {username}")
            return False

        token = token_doc.to_dict().get("token")
        if not token:
            print(f"⚠️ Token is empty for username: {username}")
            return False

        # Step 4: Create and send the FCM message
        message = messaging.Message(
            token=token,
            notification=messaging.Notification(title=ALERT_TITLE, body=body),
            # Additional data that can be handled by the app in the background
            data={
                'type': 'health_alert',
                'heart_rate': str(data_obj.heartRate),
                'movement_magnitude': f"{movement_magnitude:.2f}",
                'timestamp': data_obj.timestamp if hasattr(data_obj, 'timestamp') else ''
            }
        )

        # Send the message and log the response
        response = messaging.send(message)
        print(f"✅ Notification sent successfully. Message ID: {response}")
        return True

    except Exception as e:
        print(f"❌ Failed to send notification: {type(e).__name__}")
        return False
