from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db, MemorySession
from app.auth.jwt import verify_token, enforce_tenancy
from pydantic import BaseModel
from typing import List, Optional
import json

router = APIRouter(prefix="/memory")

class MemoryPutBody(BaseModel):
    summary: str
    metrics: dict
    tags: List[str]

@router.put("/{user_id}/sessions/{session_id}")
def put_session(user_id: str, session_id: str, body: MemoryPutBody,
                db: Session = Depends(get_db), token: dict = Depends(verify_token)):
    enforce_tenancy(user_id, token)
    key = f"{user_id}:{session_id}"
    record = db.get(MemorySession, key)
    if record:
        record.summary = body.summary
        record.metrics = body.metrics
        record.tags = body.tags
    else:
        record = MemorySession(id=key, user_id=user_id, session_id=session_id,
                               summary=body.summary, metrics=body.metrics, tags=body.tags)
        db.add(record)
    db.commit()
    return {"status": "ok", "sessionId": session_id}

@router.get("/{user_id}/context")
def get_context(user_id: str, relevantTo: Optional[str] = None,
                db: Session = Depends(get_db), token: dict = Depends(verify_token)):
    enforce_tenancy(user_id, token)
    records = db.query(MemorySession).filter(MemorySession.user_id == user_id).all()
    sessions = [{"sessionId": r.session_id, "summary": r.summary,
                 "metrics": r.metrics, "tags": r.tags} for r in records]
    # filter by relevantTo tag if provided
    if relevantTo:
        sessions = [s for s in sessions if relevantTo in (s["tags"] or [])]
    pattern_ids = list({tag for s in sessions for tag in (s["tags"] or [])})
    return {"sessions": sessions, "patternIds": pattern_ids}

@router.get("/{user_id}/sessions/{session_id}")
def get_session(user_id: str, session_id: str,
                db: Session = Depends(get_db), token: dict = Depends(verify_token)):
    enforce_tenancy(user_id, token)
    key = f"{user_id}:{session_id}"
    record = db.get(MemorySession, key)
    if not record:
        raise HTTPException(404, detail="Session not found")
    return {"userId": record.user_id, "sessionId": record.session_id,
            "summary": record.summary, "metrics": record.metrics, "tags": record.tags}