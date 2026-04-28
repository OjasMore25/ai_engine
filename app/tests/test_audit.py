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

def test_audit_not_found_session():
    token = make_jwt(USER_A)
    fake_session_id = "00000000-0000-0000-0000-000000000000"
    resp = client.post("/audit",
        json={"response": f"You showed revenge trading in session {fake_session_id}"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    audit = resp.json()["audit"]
    match = next((a for a in audit if a["sessionId"] == fake_session_id), None)
    assert match is not None
    assert match["status"] == "not_found"

def test_audit_found_session():
    """Store a session first, then audit a response referencing it."""
    token = make_jwt(USER_A)
    headers = {"Authorization": f"Bearer {token}"}
    session_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"

    client.put(f"/memory/{USER_A}/sessions/{session_id}",
               json={"summary": "test", "metrics": {
                   "planAdherenceScore": 3.0, "revengeFlagCount": 0,
                   "sessionTiltIndex": 0.0, "overtradingEvents": 0,
                   "winRateByEmotionalState": {}
               }, "tags": []},
               headers=headers)

    resp = client.post("/audit",
        json={"response": f"In session {session_id} you overtrade frequently."},
        headers=headers
    )
    assert resp.status_code == 200
    audit = resp.json()["audit"]
    match = next((a for a in audit if a["sessionId"] == session_id), None)
    assert match is not None
    assert match["status"] == "found"