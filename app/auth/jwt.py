from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
import os, uuid
from datetime import datetime, timezone

SECRET = os.getenv("JWT_SECRET", "97791d4db2aa5f689c3cc39356ce35762f0a73aa70923039d8ef72a2840a1b02")

bearer_scheme = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        if datetime.now(timezone.utc).timestamp() > payload.get("exp", 0):
            raise HTTPException(
                status_code=401,
                detail={"error": "TOKEN_EXPIRED", "traceId": str(uuid.uuid4())}
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail={"error": "INVALID_TOKEN", "traceId": str(uuid.uuid4())}
        )

def enforce_tenancy(user_id: str, token: dict):
    if token.get("sub") != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "FORBIDDEN",
                "message": "Cross-tenant access denied.",
                "traceId": str(uuid.uuid4())
            }
        )