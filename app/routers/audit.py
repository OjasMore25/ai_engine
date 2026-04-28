from fastapi import APIRouter, Depends
from app.auth.jwt import verify_token
from app.db import get_db, MemorySession
from sqlalchemy.orm import Session
from pydantic import BaseModel
import re

router = APIRouter(prefix="/audit")

UUID_PATTERN = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE
)

class AuditBody(BaseModel):
    response: str

@router.post("")
def audit_response(body: AuditBody, db: Session = Depends(get_db),
                   token: dict = Depends(verify_token)):
    found_ids = UUID_PATTERN.findall(body.response)
    results = []
    for sid in set(found_ids):
        exists = db.query(MemorySession).filter(MemorySession.session_id == sid).first()
        results.append({"sessionId": sid, "status": "found" if exists else "not_found"})
    return {"audit": results}