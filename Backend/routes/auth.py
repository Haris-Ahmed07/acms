"""
Auth Routes Module

Server-side signup and login for the `users` collection. Passwords are
hashed here, so clients never read the collection or see any password data.
"""

import hmac
import re
import threading
import time
import uuid
from collections import deque

from firebase_admin import firestore
from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from firebase.firebase_config import get_db
from utils.auth_tokens import issue_token

auth = Blueprint('auth', __name__, url_prefix='/auth')

USERS_COLLECTION = 'users'
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_.]{3,30}$')
EMAIL_PATTERN = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
MAX_EMAIL_LENGTH = 254
MIN_PASSWORD_LENGTH = 8
# werkzeug rejects nothing here, but a cap stops huge inputs from burning CPU in the hash.
MAX_PASSWORD_LENGTH = 128
PASSWORD_HASH_METHOD = 'scrypt'

LOGIN_MAX_ATTEMPTS = 10
LOGIN_WINDOW_SECONDS = 5 * 60
# Caps the memory of the limiter. At the cap, the oldest tracked key is dropped.
LOGIN_MAX_TRACKED_KEYS = 10_000
INVALID_CREDENTIALS_MESSAGE = 'Invalid username or password'
# A hash of a throwaway password. Checked for unknown users to match the cost of a real check.
DUMMY_PASSWORD_HASH = (
    'scrypt:32768:8:1$dTP4bTQDxfBWlR5j$22945655f5df86124407d9f179'
    '27af93251a750dc08b355208457f300f8c34c737ebc395e5d3b393650334c1637b61bc7689dd4be9467f97e5f1a1e1ae1c4739'
)

# In-memory and per process: it resets on restart, which is enough for a small deployment.
_login_attempts = {}
_login_attempts_lock = threading.Lock()


def _error(message, status):
    return jsonify({'error': message}), status


def _user_response(data, status, **extra):
    return jsonify({
        'userId': data.get('id'),
        'username': data.get('username'),
        'email': data.get('email'),
        **extra,
    }), status


def _find_user(field, value):
    """Returns the first users document where `field` equals `value`, or None."""
    docs = get_db().collection(USERS_COLLECTION).where(field, '==', value).limit(1).stream()
    return next(iter(docs), None)


def _is_rate_limited(key):
    """Records an attempt for `key` and tells if it is over the limit."""
    with _login_attempts_lock:
        return _record_attempt(key)


def _record_attempt(key):
    """The body of _is_rate_limited. The caller holds _login_attempts_lock."""
    now = time.monotonic()
    attempts = _login_attempts.get(key)
    if attempts is not None:
        while attempts and now - attempts[0] > LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        if not attempts:
            del _login_attempts[key]
            attempts = None
    if attempts is None:
        if len(_login_attempts) >= LOGIN_MAX_TRACKED_KEYS:
            del _login_attempts[next(iter(_login_attempts))]
        attempts = _login_attempts[key] = deque()
    elif len(attempts) >= LOGIN_MAX_ATTEMPTS:
        return True
    attempts.append(now)
    return False


def _read_json_fields(*names):
    """Returns the named string fields from the JSON body, or None if any is missing or not a string."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None
    values = [body.get(name) for name in names]
    if not all(isinstance(value, str) for value in values):
        return None
    return values


@auth.route('/signup', methods=['POST'])
def signup():
    fields = _read_json_fields('username', 'email', 'password')
    if fields is None:
        return _error('username, email and password are required', 400)
    username, email, password = fields
    username = username.strip()
    email = email.strip().lower()

    if not USERNAME_PATTERN.match(username):
        return _error('Username must be 3-30 characters: letters, numbers, "_" or "."', 400)
    if len(email) > MAX_EMAIL_LENGTH or not EMAIL_PATTERN.match(email):
        return _error('Invalid email format', 400)
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        return _error(
            f'Password must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters', 400)

    try:
        if _find_user('username', username) is not None:
            return _error('Username already taken', 409)
        if _find_user('email', email) is not None:
            return _error('Email already registered', 409)

        user = {
            'id': str(uuid.uuid4()),
            'username': username,
            'email': email,
            'password_hash': generate_password_hash(password, method=PASSWORD_HASH_METHOD),
        }
        get_db().collection(USERS_COLLECTION).add(user)
    except Exception as e:
        # Log the type only: the message could echo user data.
        print(f"❌ Error in /auth/signup: {type(e).__name__}")
        return _error('Could not create the account', 500)

    return _user_response(user, 201, token=issue_token(username))


@auth.route('/login', methods=['POST'])
def login():
    fields = _read_json_fields('username', 'password')
    if fields is None:
        return _error('username and password are required', 400)
    username, password = fields
    username = username.strip()
    if not username or not password or len(password) > MAX_PASSWORD_LENGTH:
        return _error('username and password are required', 400)

    # Keyed by IP and username so one attacker cannot lock out a user from everywhere.
    if _is_rate_limited((request.remote_addr, username.lower())):
        return _error('Too many login attempts. Try again later.', 429)

    try:
        doc = _find_user('username', username)
        if doc is None:
            # Same work as a wrong password, so the timing does not show which usernames exist.
            check_password_hash(DUMMY_PASSWORD_HASH, password)
            return _error(INVALID_CREDENTIALS_MESSAGE, 401)
        data = doc.to_dict()

        password_hash = data.get('password_hash')
        if password_hash:
            valid = check_password_hash(password_hash, password)
        else:
            # Legacy account with a plaintext password: verify, then upgrade it to a hash.
            legacy = data.get('password')
            valid = isinstance(legacy, str) and hmac.compare_digest(
                legacy.encode('utf-8'), password.encode('utf-8'))
            if valid:
                doc.reference.update({
                    'password_hash': generate_password_hash(password, method=PASSWORD_HASH_METHOD),
                    'password': firestore.DELETE_FIELD,
                })

        if not valid:
            return _error(INVALID_CREDENTIALS_MESSAGE, 401)
    except Exception as e:
        print(f"❌ Error in /auth/login: {type(e).__name__}")
        return _error('Could not sign in', 500)

    return _user_response(data, 200, token=issue_token(data['username']))
