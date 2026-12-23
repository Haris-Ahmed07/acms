"""/receive in both detection modes. Firebase, Firestore and FCM are mocked."""

import os
import sys
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from flask import Flask

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)
sys.path.insert(0, os.path.join(os.path.dirname(BACKEND_DIR), "ml"))

from utils import detectors  # noqa: E402  (before the stub, so routes shares this module)
import generate_data  # noqa: E402
from utils.auth_tokens import issue_token  # noqa: E402

with patch.dict(sys.modules, {"firebase.firebase_config": MagicMock()}):
    from routes import routes as routes_module  # noqa: E402


@pytest.fixture
def client(monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(routes_module.routes)
    monkeypatch.setattr(routes_module, "get_username_by_user_id", lambda _user_id: "kid")
    monkeypatch.setattr(routes_module, "send_data_to_firestore", lambda _data, _username: "doc1")
    notify = MagicMock(return_value=True)
    monkeypatch.setattr(routes_module, "send_notification", notify)
    test_client = app.test_client()
    test_client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {issue_token('kid')}"
    yield test_client, notify
    detectors.reset_detector()


def post_sequence(test_client, kind, seed):
    rng = np.random.default_rng(seed)
    hr, accel = generate_data.make_sequence(rng, kind, *generate_data.FALLBACK_NORMAL_HR)
    statuses = [
        test_client.post(
            "/receive",
            json={"userId": "u1", "heartRate": float(h), "accelerometer": a.tolist()},
        ).status_code
        for h, a in zip(hr, accel)
    ]
    return statuses


def test_threshold_mode_alerts_on_high_heart_rate(client, monkeypatch):
    test_client, notify = client
    monkeypatch.setenv("DETECTION_MODE", "threshold")
    detectors.reset_detector()
    body = {"userId": "u1", "heartRate": 130, "accelerometer": [0, 0, 1]}
    assert test_client.post("/receive", json=body).status_code == 201
    notify.assert_called_once()
    notify.reset_mock()
    body["heartRate"] = 80
    assert test_client.post("/receive", json=body).status_code == 201
    notify.assert_not_called()


def test_lstm_mode_alerts_on_meltdown_sequence(client, monkeypatch):
    test_client, notify = client
    monkeypatch.setenv("DETECTION_MODE", "lstm")
    detectors.reset_detector()
    assert set(post_sequence(test_client, "meltdown", 910)) == {201}
    assert notify.called


def test_lstm_mode_stays_quiet_on_calm_sequence(client, monkeypatch):
    test_client, notify = client
    monkeypatch.setenv("DETECTION_MODE", "lstm")
    detectors.reset_detector()
    assert set(post_sequence(test_client, "calm", 911)) == {201}
    notify.assert_not_called()


def test_lstm_mode_with_missing_model_still_works(client, monkeypatch):
    test_client, notify = client
    monkeypatch.setenv("DETECTION_MODE", "lstm")
    monkeypatch.setattr(detectors.LstmModel, "load", MagicMock(side_effect=FileNotFoundError("x")))
    detectors.reset_detector()
    body = {"userId": "u1", "heartRate": 130, "accelerometer": [0, 0, 1]}
    assert test_client.post("/receive", json=body).status_code == 201
    notify.assert_called_once()
