from fastapi import APIRouter
from app.db import engine
from sqlalchemy import text

router = APIRouter()

@router.get("/health")
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "ok"
    except:
        db_status = "error"
    return {"status": "ok", "db": db_status}