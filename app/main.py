from fastapi import FastAPI
from fastapi.security import HTTPBearer
from app.db import init_db
from app.routers import memory, session, audit, health

security = HTTPBearer()

app = FastAPI(
    title="NevUp AI Engine",
    version="0.1.0",
    swagger_ui_init_oauth={},
)

@app.on_event("startup")
async def startup():
    init_db()

app.include_router(memory.router)
app.include_router(session.router)
app.include_router(audit.router)
app.include_router(health.router)