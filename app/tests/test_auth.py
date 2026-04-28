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
USER_B = "fcd434aa-2201-4060-aeb2-f44c77aa0683"

def test_cross_tenant_returns_403():
    """User A's token must not access User B's memory."""
    token = make_jwt(USER_A)
    response = client.get(
        f"/memory/{USER_B}/context",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403
    body = response.json()
    assert body["detail"]["error"] == "FORBIDDEN"

def test_no_token_returns_401():
    response = client.get(f"/memory/{USER_A}/context")
    assert response.status_code == 401

def test_expired_token_returns_401():
    header = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}))
    payload = b64url(json.dumps({"sub": USER_A, "iat": 1000000, "exp": 1000001, "role": "trader"}))
    sig_input = f"{header}.{payload}"
    sig = hmac.new(SECRET.encode(), sig_input.encode(), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
    token = f"{header}.{payload}.{sig_b64}"
    response = client.get(f"/memory/{USER_A}/context",
                          headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401

def test_own_data_returns_200():
    """User A can access their own memory."""
    token = make_jwt(USER_A)
    response = client.get(
        f"/memory/{USER_A}/context",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200