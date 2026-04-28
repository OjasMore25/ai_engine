from datetime import datetime
from typing import List, Dict, Any
from collections import defaultdict

def parse_dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def detect_revenge_trading(trades: List[Dict]) -> List[Dict]:
    flags = []
    closed = [t for t in trades if t.get("status") == "closed" and t.get("exitAt") and t.get("exitPrice")]
    for trade in trades:
        if trade.get("status") != "open" and trade.get("status") != "closed":
            continue
        for prev in closed:
            if prev.get("tradeId") == trade.get("tradeId"):
                continue
            try:
                loss = ((prev["exitPrice"] - prev["entryPrice"]) *
                        (1 if prev["direction"] == "long" else -1))
                if loss >= 0:
                    continue
                gap = (parse_dt(trade["entryAt"]) - parse_dt(prev["exitAt"])).total_seconds()
                if 0 < gap < 90 and trade.get("emotionalState") in ("anxious", "fearful"):
                    flags.append({
                        "signal": "revenge_trading",
                        "tradeId": trade["tradeId"],
                        "sessionId": trade["sessionId"],
                        "detail": f"Opened {int(gap)}s after losing close, state={trade.get('emotionalState')}"
                    })
            except Exception:
                pass
    return flags

def detect_overtrading(trades: List[Dict]) -> List[Dict]:
    flags = []
    if not trades:
        return flags
    # sliding 30-min window
    sorted_trades = sorted(trades, key=lambda t: t.get("entryAt", ""))
    for i, anchor in enumerate(sorted_trades):
        try:
            anchor_dt = parse_dt(anchor["entryAt"])
            window = [t for t in sorted_trades[i:]
                      if (parse_dt(t["entryAt"]) - anchor_dt).total_seconds() <= 1800]
            if len(window) > 10:
                flags.append({
                    "signal": "overtrading",
                    "tradeId": anchor["tradeId"],
                    "sessionId": anchor["sessionId"],
                    "detail": f"{len(window)} trades in 30-min window starting {anchor['entryAt']}"
                })
                break  # one flag per session is enough
        except Exception:
            pass
    return flags

def detect_session_tilt(trades: List[Dict]) -> List[Dict]:
    flags = []
    sessions = defaultdict(list)
    for t in trades:
        sessions[t.get("sessionId")].append(t)

    for session_id, session_trades in sessions.items():
        closed = [t for t in session_trades if t.get("status") == "closed" and t.get("exitPrice")]
        if not closed:
            continue
        losses = [t for t in closed if
                  ((t.get("exitPrice", 0) - t.get("entryPrice", 0)) *
                   (1 if t.get("direction") == "long" else -1)) < 0]
        ratio = len(losses) / len(closed)
        if ratio > 0.6:
            flags.append({
                "signal": "session_tilt",
                "sessionId": session_id,
                "tradeId": closed[0]["tradeId"],
                "detail": f"Loss ratio={ratio:.2f} ({len(losses)}/{len(closed)}) in session"
            })
    return flags

def detect_plan_non_adherence(trades: List[Dict]) -> List[Dict]:
    flags = []
    rated = [t for t in trades if t.get("planAdherence") is not None]
    if len(rated) < 3:
        return flags
    # rolling 10-trade window
    for i in range(len(rated) - 9):
        window = rated[i:i+10]
        avg = sum(t["planAdherence"] for t in window) / len(window)
        if avg < 2.5:
            flags.append({
                "signal": "plan_non_adherence",
                "tradeId": window[-1]["tradeId"],
                "sessionId": window[-1]["sessionId"],
                "detail": f"Rolling 10-trade planAdherence avg={avg:.2f}"
            })
            break
    return flags

def detect_fomo_entries(trades: List[Dict]) -> List[Dict]:
    flags = []
    greedy = [t for t in trades if t.get("emotionalState") == "greedy"]
    if len(greedy) >= 3:
        flags.append({
            "signal": "fomo_entries",
            "tradeId": greedy[0]["tradeId"],
            "sessionId": greedy[0]["sessionId"],
            "detail": f"{len(greedy)} trades entered with emotionalState=greedy"
        })
    return flags

def run_all_detectors(trades: List[Dict]) -> List[Dict]:
    signals = []
    signals += detect_revenge_trading(trades)
    signals += detect_overtrading(trades)
    signals += detect_session_tilt(trades)
    signals += detect_plan_non_adherence(trades)
    signals += detect_fomo_entries(trades)
    return signals