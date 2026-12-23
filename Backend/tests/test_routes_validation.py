"""Input validation and error handling of /receive and /save_fcm_token. Firebase is mocked."""

import os
import sys
from unittest.mock import MagicMock, patch

import pytest
from flask import Flask

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

with patch.dict(sys.modules, {"firebase.firebase_config": MagicMock()}):
    from routes import routes as routes_module  # noqa: E402

from utils import auth_tokens  # noqa: E402
from utils.auth_tokens import issue_token  # noqa: E402

GOOD_BODY = {"userId": "u1", "heartRate": 80, "accelerometer": [0.0, 0.1, 1.0]}
GOOD_TOKEN_BODY = {"username": "kid", "token": "abc"}


def bearer(username):
    return {"Authorization": f"Bearer {issue_token(username)}"}


def logged_in_client(app, username="kid"):
    """A test client that sends a valid token for `username` with every request."""
    test_client = app.test_client()
    test_client.environ_base["HTTP_AUTHORIZATION"] = bearer(username)["Authorization"]
    return test_client


@pytest.fixture
def client(monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(routes_module.routes)
    monkeypatch.setattr(routes_module, "get_username_by_user_id", lambda uid: "kid" if uid == "u1" else None)
    save = MagicMock(return_value="doc1")
    monkeypatch.setattr(routes_module, "send_data_to_firestore", save)
    monkeypatch.setattr(routes_module, "send_notification", MagicMock())
    monkeypatch.setattr(routes_module, "detect", MagicMock(return_value=MagicMock(is_hyper=False)))
    return logged_in_client(app), save


@pytest.mark.parametrize("heart_rate", [-1, 301, "80", None, True, float("nan"), float("inf")])
def test_receive_rejects_bad_heart_rate(client, heart_rate):
    test_client, save = client
    res = test_client.post("/receive", json={**GOOD_BODY, "heartRate": heart_rate})
    assert res.status_code == 400
    save.assert_not_called()


@pytest.mark.parametrize("accelerometer", [
    [1, 2], [1, 2, "3"], "1,2,3", None, {"x": 1, "y": 2}, {"x": 1, "y": 2, "z": None}, [1, 2, float("nan")],
])
def test_receive_rejects_bad_accelerometer(client, accelerometer):
    test_client, save = client
    res = test_client.post("/receive", json={**GOOD_BODY, "accelerometer": accelerometer})
    assert res.status_code == 400
    save.assert_not_called()


@pytest.mark.parametrize("body", [None, [], {}, {"userId": "u1"}, {**GOOD_BODY, "userId": ""}, {**GOOD_BODY, "userId": 5}])
def test_receive_rejects_bad_body(client, body):
    test_client, save = client
    assert test_client.post("/receive", json=body).status_code == 400
    save.assert_not_called()


def test_receive_unknown_user_is_404(client):
    test_client, save = client
    res = test_client.post("/receive", json={**GOOD_BODY, "userId": "nobody"})
    assert res.status_code == 404
    save.assert_not_called()


def test_receive_accepts_object_accelerometer_and_stores_a_list(client):
    test_client, save = client
    body = {**GOOD_BODY, "accelerometer": {"x": 0, "y": 0.5, "z": 1}}
    assert test_client.post("/receive", json=body).status_code == 201
    assert save.call_args.args[0].accelerometer == [0, 0.5, 1]


def test_receive_save_failure_returns_generic_500(client):
    test_client, save = client
    save.side_effect = RuntimeError("secret firestore detail")
    res = test_client.post("/receive", json=GOOD_BODY)
    assert res.status_code == 500
    assert "secret" not in res.get_data(as_text=True)


@pytest.fixture
def token_client(monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(routes_module.routes)
    monkeypatch.setattr(routes_module, "username_exists", lambda name: name == "kid")
    db = MagicMock()
    monkeypatch.setattr(routes_module, "get_db", lambda: db)
    return logged_in_client(app), db


def test_save_token_success(token_client):
    test_client, db = token_client
    res = test_client.post("/save_fcm_token", json={"username": "kid", "token": "abc"})
    assert res.status_code == 200
    db.collection.return_value.document.return_value.set.assert_called_once_with({"token": "abc"})


@pytest.mark.parametrize("body", [
    None, {}, {"username": "kid"}, {"token": "abc"},
    {"username": "kid", "token": ""}, {"username": "kid", "token": "   "}, {"username": "kid", "token": 5},
    {"username": "", "token": "abc"}, {"username": 5, "token": "abc"},
])
def test_save_token_rejects_bad_input(token_client, body):
    test_client, db = token_client
    assert test_client.post("/save_fcm_token", json=body).status_code == 400
    db.collection.assert_not_called()


def test_save_token_unknown_user_is_404(token_client):
    test_client, db = token_client
    res = test_client.post(
        "/save_fcm_token", json={"username": "ghost", "token": "abc"}, headers=bearer("ghost"))
    assert res.status_code == 404
    db.collection.assert_not_called()


def test_save_token_failure_returns_generic_500(token_client):
    test_client, db = token_client
    db.collection.side_effect = RuntimeError("secret firestore detail")
    res = test_client.post("/save_fcm_token", json={"username": "kid", "token": "abc"})
    assert res.status_code == 500
    assert "secret" not in res.get_data(as_text=True)


BAD_TOKEN_HEADERS = [
    {},
    {"Authorization": ""},
    {"Authorization": "Bearer"},
    {"Authorization": "Bearer not-a-real-token"},
    {"Authorization": "Basic abc"},
    {"Authorization": f"Token {issue_token('kid')}"},
]


def _unauthenticated(test_client, headers):
    test_client.environ_base.pop("HTTP_AUTHORIZATION", None)
    return headers


@pytest.mark.parametrize("headers", BAD_TOKEN_HEADERS)
def test_receive_without_valid_token_is_401(client, headers):
    test_client, save = client
    res = test_client.post("/receive", json=GOOD_BODY, headers=_unauthenticated(test_client, headers))
    assert res.status_code == 401
    save.assert_not_called()


@pytest.mark.parametrize("headers", BAD_TOKEN_HEADERS)
def test_save_token_without_valid_token_is_401(token_client, headers):
    test_client, db = token_client
    res = test_client.post(
        "/save_fcm_token", json=GOOD_TOKEN_BODY, headers=_unauthenticated(test_client, headers))
    assert res.status_code == 401
    db.collection.assert_not_called()


def test_expired_token_is_401(client, monkeypatch):
    test_client, save = client
    monkeypatch.setattr(auth_tokens, "TOKEN_MAX_AGE_SECONDS", -1)
    assert test_client.post("/receive", json=GOOD_BODY).status_code == 401
    save.assert_not_called()


def test_receive_with_another_users_token_is_403(client):
    test_client, save = client
    res = test_client.post("/receive", json=GOOD_BODY, headers=bearer("someone_else"))
    assert res.status_code == 403
    save.assert_not_called()


def test_save_token_with_another_users_token_is_403(token_client):
    test_client, db = token_client
    res = test_client.post("/save_fcm_token", json=GOOD_TOKEN_BODY, headers=bearer("someone_else"))
    assert res.status_code == 403
    db.collection.assert_not_called()


def test_receive_with_valid_token_succeeds(client):
    test_client, save = client
    assert test_client.post("/receive", json=GOOD_BODY, headers=bearer("kid")).status_code == 201
    save.assert_called_once()
