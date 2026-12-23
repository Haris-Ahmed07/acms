"""
Auth Token Module

Issues and checks the signed login tokens. A token holds the username and is signed
with AUTH_SECRET_KEY. The token expires after AUTH_TOKEN_MAX_AGE_SECONDS.
"""

import logging
import os
import secrets
from functools import wraps

from flask import g, jsonify, request
from itsdangerous import BadData, URLSafeTimedSerializer

logger = logging.getLogger(__name__)

DEFAULT_TOKEN_MAX_AGE_SECONDS = 30 * 24 * 60 * 60
BEARER_PREFIX = "Bearer "
SECRET_BYTES = 32
TOKEN_SALT = "acms-auth-token"


def _read_max_age_seconds():
    """Read AUTH_TOKEN_MAX_AGE_SECONDS from the environment; a bad value keeps the default."""
    raw = os.getenv("AUTH_TOKEN_MAX_AGE_SECONDS")
    if raw is None or not raw.strip():
        return DEFAULT_TOKEN_MAX_AGE_SECONDS
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value <= 0:
        logger.warning("Invalid AUTH_TOKEN_MAX_AGE_SECONDS, using %s", DEFAULT_TOKEN_MAX_AGE_SECONDS)
        return DEFAULT_TOKEN_MAX_AGE_SECONDS
    return value


def _read_secret_key():
    """Read AUTH_SECRET_KEY. Without it, use a random key that lasts until the process stops."""
    secret = os.getenv("AUTH_SECRET_KEY")
    if secret and secret.strip():
        return secret
    logger.warning(
        "AUTH_SECRET_KEY is not set. Using a random key: all login tokens reset on restart.")
    return secrets.token_urlsafe(SECRET_BYTES)


TOKEN_MAX_AGE_SECONDS = _read_max_age_seconds()
_serializer = URLSafeTimedSerializer(_read_secret_key(), salt=TOKEN_SALT)


def issue_token(username):
    """Returns a signed token for `username`."""
    return _serializer.dumps(username)


def verify_token(token):
    """Returns the username in `token`, or None if the token is bad or expired."""
    try:
        username = _serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except BadData:
        return None
    return username if isinstance(username, str) and username else None


def require_auth(view):
    """Needs a valid "Authorization: Bearer <token>" header. Sets g.auth_username, else 401."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        token = header[len(BEARER_PREFIX):].strip() if header.startswith(BEARER_PREFIX) else ""
        username = verify_token(token) if token else None
        if username is None:
            return jsonify({"error": "Missing or invalid token"}), 401
        g.auth_username = username
        return view(*args, **kwargs)
    return wrapper
