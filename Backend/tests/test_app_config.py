"""CORS origin parsing. Importing app needs Firebase, so the heavy modules are stubbed."""

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

with patch.dict(sys.modules, {"firebase.firebase_config": MagicMock()}):
    with patch("dotenv.load_dotenv"):
        import app as app_module  # noqa: E402


LOCAL_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_unset_allows_only_local_dev_origins():
    assert app_module.parse_cors_origins(None) == LOCAL_ORIGINS
    assert app_module.parse_cors_origins("  ,  ") == LOCAL_ORIGINS


def test_star_allows_all():
    assert app_module.parse_cors_origins("*") == "*"
    assert app_module.parse_cors_origins("http://a.example, *") == "*"


def test_default_cors_header_for_unlisted_origin():
    client = app_module.app.test_client()
    allowed = client.get("/test", headers={"Origin": "http://localhost:5173"})
    blocked = client.get("/test", headers={"Origin": "https://evil.example"})
    assert allowed.headers.get("Access-Control-Allow-Origin") == "http://localhost:5173"
    assert "Access-Control-Allow-Origin" not in blocked.headers


def test_comma_separated_origins_are_trimmed():
    raw = "http://localhost:5173, http://192.168.1.10:5173 ,"
    assert app_module.parse_cors_origins(raw) == [
        "http://localhost:5173",
        "http://192.168.1.10:5173",
    ]
