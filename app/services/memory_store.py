from sqlalchemy.orm import Session
from app.db import MemorySession
from typing import Optional, List

def upsert_session(db: Session, user_id: str, session_id: str,
                   summary: str, metrics: dict, tags: list) -> MemorySession:
    key = f"{user_id}:{session_id}"
    record = db.get(MemorySession, key)
    if record:
        record.summary = summary
        record.metrics = metrics
        record.tags = tags
    else:
        record = MemorySession(
            id=key, user_id=user_id, session_id=session_id,
            summary=summary, metrics=metrics, tags=tags
        )
        db.add(record)
    db.commit()
    db.refresh(record)
    return record

def get_session(db: Session, user_id: str, session_id: str) -> Optional[MemorySession]:
    key = f"{user_id}:{session_id}"
    return db.get(MemorySession, key)

def get_context(db: Session, user_id: str, relevant_to: Optional[str] = None) -> List[MemorySession]:
    query = db.query(MemorySession).filter(MemorySession.user_id == user_id)
    records = query.all()
    if relevant_to:
        records = [r for r in records if relevant_to in (r.tags or [])]
    return records

def session_exists(db: Session, session_id: str) -> bool:
    return db.query(MemorySession).filter(
        MemorySession.session_id == session_id
    ).first() is not None