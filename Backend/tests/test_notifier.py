"""Alert history and push in utils/notifier. Firestore and FCM are mocked."""

import os
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import notifier  # noqa: E402


@pytest.fixture
def env(monkeypatch):
    """Mocked Firestore (token present) and messaging. Alert state is reset for each test."""
    db = MagicMock()
    token_doc = db.collection.return_value.document.return_value.get.return_value
    token_doc.exists = True
    token_doc.to_dict.return_value = {"token": "fcm-token"}
    monkeypatch.setattr(notifier.firestore, "client", lambda: db)
    monkeypatch.setattr(notifier, "get_username_by_user_id", lambda _uid: "kid")
    send = MagicMock(return_value="msg1")
    monkeypatch.setattr(notifier.messaging, "send", send)
    monkeypatch.setattr(notifier, "ALERT_COOLDOWN_SECONDS", 120)
    notifier._last_alert_at.clear()
    notifier._last_history_at.clear()
    return db, send


def reading(user_id="u1"):
    return SimpleNamespace(userId=user_id, heartRate=130, accelerometer=[0, 0, 1], timestamp="t")


def history_adds(db):
    """The documents written to the `kid_alerts` collection."""
    return [
        call.args[0]
        for call in db.collection.return_value.add.call_args_list
    ]


def test_alert_writes_history_and_sends_push(env):
    db, send = env
    assert notifier.send_notification(reading()) is True
    send.assert_called_once()
    entries = history_adds(db)
    assert len(entries) == 1
    assert entries[0]["heartRate"] == "130"
    assert entries[0]["userId"] == "u1"
    db.collection.assert_any_call("kid_alerts")


def test_history_is_written_before_the_push(env):
    db, send = env
    order = []
    db.collection.return_value.add.side_effect = lambda _doc: order.append("history")
    send.side_effect = lambda _msg: order.append("push") or "msg1"
    notifier.send_notification(reading())
    assert order == ["history", "push"]


def test_cooldown_blocks_a_second_alert(env):
    db, send = env
    assert notifier.send_notification(reading()) is True
    assert notifier.send_notification(reading()) is False
    send.assert_called_once()
    assert len(history_adds(db)) == 1


def test_push_failure_still_records_history_and_allows_retry(env):
    db, send = env
    send.side_effect = RuntimeError("fcm down")
    assert notifier.send_notification(reading()) is False
    assert len(history_adds(db)) == 1
    # The slot is free again: the next reading retries the push, with no duplicate history.
    send.side_effect = None
    send.return_value = "msg2"
    assert notifier.send_notification(reading()) is True
    assert len(history_adds(db)) == 1


def test_missing_fcm_token_still_records_history(env):
    db, send = env
    db.collection.return_value.document.return_value.get.return_value.exists = False
    assert notifier.send_notification(reading()) is False
    send.assert_not_called()
    assert len(history_adds(db)) == 1


def test_history_failure_does_not_block_the_push(env):
    db, send = env
    db.collection.return_value.add.side_effect = RuntimeError("firestore down")
    assert notifier.send_notification(reading()) is True
    send.assert_called_once()


def test_history_is_retried_after_a_failed_write(env):
    db, send = env
    db.collection.return_value.add.side_effect = RuntimeError("firestore down")
    send.side_effect = RuntimeError("fcm down")
    assert notifier.send_notification(reading()) is False
    db.collection.return_value.add.side_effect = None
    assert notifier.send_notification(reading()) is False
    assert db.collection.return_value.add.call_count == 2
