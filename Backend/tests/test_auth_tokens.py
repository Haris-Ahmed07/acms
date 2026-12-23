"""Token checks in utils/auth_tokens."""

import os
import sys

from itsdangerous import URLSafeTimedSerializer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import auth_tokens  # noqa: E402


def test_valid_token_returns_the_username():
    assert auth_tokens.verify_token(auth_tokens.issue_token("kid")) == "kid"


def test_tampered_token_is_rejected():
    token = auth_tokens.issue_token("kid")
    # Change the first character of the payload part. The signature no longer matches.
    tampered = ("B" if token[0] != "B" else "C") + token[1:]
    assert auth_tokens.verify_token(tampered) is None


def test_token_signed_with_another_key_is_rejected():
    other = URLSafeTimedSerializer("another-secret", salt=auth_tokens.TOKEN_SALT)
    assert auth_tokens.verify_token(other.dumps("kid")) is None


def test_expired_token_is_rejected(monkeypatch):
    token = auth_tokens.issue_token("kid")
    monkeypatch.setattr(auth_tokens, "TOKEN_MAX_AGE_SECONDS", -1)
    assert auth_tokens.verify_token(token) is None


def test_garbage_token_is_rejected():
    assert auth_tokens.verify_token("not-a-token") is None
