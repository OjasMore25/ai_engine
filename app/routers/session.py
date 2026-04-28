from fastapi import APIRouter, Depends
from app.auth.jwt import verify_token, enforce_tenancy
from app.services.coaching import stream_coaching
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone

router = APIRouter(prefix="/session")

class TradeEvent(BaseModel):
    tradeId: str
    userId: str
    sessionId: str
    asset: str
    direction: str
    entryPrice: float
    exitPrice: Optional[float] = None
    status: str
    planAdherence: Optional[int] = None
    emotionalState: Optional[str] = None
    entryRationale: Optional[str] = None
    entryAt: str
    exitAt: Optional[str] = None

class SessionEventsBody(BaseModel):
    userId: str
    events: List[TradeEvent]

def detect_signals(events: List[TradeEvent]) -> List[str]:
    signals = []
    closed = [e for e in events if e.status == "closed" and e.exitPrice]

    # Revenge trading: trade opens < 90s after losing close, emotional state anxious/fearful
    for i, trade in enumerate(events):
        for prev in closed:
            if prev.tradeId == trade.tradeId:
                continue
            loss = (prev.exitPrice - prev.entryPrice) if prev.direction == "long" else (prev.entryPrice - prev.exitPrice)
            if loss < 0:
                try:
                    prev_exit = datetime.fromisoformat(prev.exitAt.replace("Z", "+00:00"))
                    curr_entry = datetime.fromisoformat(trade.entryAt.replace("Z", "+00:00"))
                    gap = (curr_entry - prev_exit).total_seconds()
                    if 0 < gap < 90 and trade.emotionalState in ("anxious", "fearful"):
                        signals.append("revenge_trading")
                except:
                    pass

    # Overtrading: > 10 trades in 30 min window
    if len(events) > 10:
        signals.append("overtrading")

    # Low plan adherence
    ratings = [e.planAdherence for e in events if e.planAdherence]
    if ratings and sum(ratings) / len(ratings) < 2.5:
        signals.append("plan_non_adherence")

    # FOMO: rapid entries with greedy state
    greedy = [e for e in events if e.emotionalState == "greedy"]
    if len(greedy) >= 3:
        signals.append("fomo_entries")

    # Session tilt: majority loss-following trades
    losses = [e for e in closed if (e.exitPrice - e.entryPrice if e.direction == "long" else e.entryPrice - e.exitPrice) < 0]
    if closed and len(losses) / len(closed) > 0.6:
        signals.append("session_tilt")

    return list(set(signals))

@router.post("/events")
async def session_events(body: SessionEventsBody, token: dict = Depends(verify_token)):
    enforce_tenancy(body.userId, token)
    signals = detect_signals(body.events)

    async def generate():
        async for chunk in stream_coaching(body.userId, body.events, signals):
            yield {"data": chunk}

    return EventSourceResponse(generate())