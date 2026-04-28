from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum

class AssetClass(str, Enum):
    equity = "equity"
    crypto = "crypto"
    forex = "forex"

class Direction(str, Enum):
    long = "long"
    short = "short"

class TradeStatus(str, Enum):
    open = "open"
    closed = "closed"
    cancelled = "cancelled"

class EmotionalState(str, Enum):
    calm = "calm"
    anxious = "anxious"
    greedy = "greedy"
    fearful = "fearful"
    neutral = "neutral"

class TradeSchema(BaseModel):
    tradeId: str
    userId: str
    asset: str
    assetClass: AssetClass
    direction: Direction
    entryPrice: float
    exitPrice: Optional[float] = None
    quantity: float
    entryAt: str
    exitAt: Optional[str] = None
    status: TradeStatus
    planAdherence: Optional[int] = Field(None, ge=1, le=5)
    emotionalState: Optional[EmotionalState] = None
    entryRationale: Optional[str] = Field(None, max_length=500)
    sessionId: str

class BehavioralMetrics(BaseModel):
    planAdherenceScore: Optional[float] = None
    revengeFlagCount: int = 0
    sessionTiltIndex: Optional[float] = None
    overtradingEvents: int = 0
    winRateByEmotionalState: dict = {}

class MemoryPutBody(BaseModel):
    summary: str
    metrics: BehavioralMetrics
    tags: List[str]

class SessionEventsBody(BaseModel):
    userId: str
    sessionId: str
    events: List[TradeSchema]

class AuditBody(BaseModel):
    response: str

class AuditResult(BaseModel):
    sessionId: str
    status: str  # "found" | "not_found"

class AuditResponse(BaseModel):
    audit: List[AuditResult]

class ContextResponse(BaseModel):
    sessions: List[dict]
    patternIds: List[str]

class HealthResponse(BaseModel):
    status: str
    db: str