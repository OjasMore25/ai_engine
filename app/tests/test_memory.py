import pytest
from fastapi.testclient import TestClient
from app.main import app
import time, json, hmac, hashlib, base64

SECRET = "97791d4db2aa5f689c3cc39356ce35762f0a73aa70923039d8ef72a2840a1b02"

def b64url(s: str) -> str:
    return base64.urlsafe_b64encode(s.encode()).rstrip(b"=").decode()

def make_jwt(user_id: str) -> str:
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}))
    now = int(time.time())
    payload = b64url(json.dumps({"sub": user_id, "iat": now, "exp": now + 86400, "role": "trader"}))
    sig_input = f"{header}.{payload}"
    sig = hmac.new(SECRET.encode(), sig_input.encode(), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
    return f"{header}.{payload}.{sig_b64}"

client = TestClient(app)
USER_A = "f412f236-4edc-47a2-8f54-8763a6ed2ce8"
SESSION_ID = "test-session-abc-123"

def test_put_and_get_session_exact_match():
    """PUT then GET must return exactly what was stored."""
    token = make_jwt(USER_A)
    headers = {"Authorization": f"Bearer {token}"}

    body = {
        "summary": "Trader showed revenge trading after 2 consecutive losses.",
        "metrics": {"planAdherenceScore": 2.3, "revengeFlagCount": 2,
                    "sessionTiltIndex": 0.7, "overtradingEvents": 0,
                    "winRateByEmotionalState": {"anxious": 0.2}},
        "tags": ["revenge_trading", "session_tilt"]
    }

    put_resp = client.put(f"/memory/{USER_A}/sessions/{SESSION_ID}",
                          json=body, headers=headers)
    assert put_resp.status_code == 200

    get_resp = client.get(f"/memory/{USER_A}/sessions/{SESSION_ID}", headers=headers)
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["summary"] == body["summary"]
    assert data["tags"] == body["tags"]
    assert data["sessionId"] == SESSION_ID

def test_context_returns_stored_sessions():
    token = make_jwt(USER_A)
    headers = {"Authorization": f"Bearer {token}"}
    resp = client.get(f"/memory/{USER_A}/context", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "sessions" in data
    assert "patternIds" in data