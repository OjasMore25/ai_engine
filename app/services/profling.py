import json
from typing import Optional

def load_seed_data(path: str = "data/nevup_seed_dataset.json") -> list:
    with open(path) as f:
        return json.load(f)

def build_profile(trader: dict) -> dict:
    trades = trader.get("trades", [])
    sessions = trader.get("sessions", [])
    user_id = trader.get("userId")
    name = trader.get("name", "Unknown")
    pathology = trader.get("pathology", None)

    evidence = []
    patterns = []

    # Revenge trading evidence
    closed = [t for t in trades if t.get("status") == "closed" and t.get("exitAt")]
    for i, trade in enumerate(trades):
        for prev in closed:
            if prev.get("tradeId") == trade.get("tradeId"):
                continue
            try:
                from datetime import datetime
                prev_exit = datetime.fromisoformat(prev["exitAt"].replace("Z", "+00:00"))
                curr_entry = datetime.fromisoformat(trade["entryAt"].replace("Z", "+00:00"))
                gap = (curr_entry - prev_exit).total_seconds()
                loss = ((prev.get("exitPrice", 0) - prev.get("entryPrice", 0)) *
                        (1 if prev.get("direction") == "long" else -1))
                if 0 < gap < 90 and loss < 0 and trade.get("emotionalState") in ("anxious", "fearful"):
                    evidence.append({
                        "pattern": "revenge_trading",
                        "sessionId": trade.get("sessionId"),
                        "tradeId": trade.get("tradeId"),
                        "detail": f"Trade opened {int(gap)}s after losing close, emotionalState={trade.get('emotionalState')}"
                    })
                    if "revenge_trading" not in patterns:
                        patterns.append("revenge_trading")
            except Exception:
                pass

    # Overtrading evidence
    if len(trades) > 50:
        evidence.append({
            "pattern": "overtrading",
            "sessionId": trades[0].get("sessionId") if trades else None,
            "tradeId": trades[0].get("tradeId") if trades else None,
            "detail": f"Trader has {len(trades)} total trades — exceeds overtrading threshold of 50"
        })
        patterns.append("overtrading")

    # FOMO entries evidence
    greedy_trades = [t for t in trades if t.get("emotionalState") == "greedy"]
    if len(greedy_trades) >= 3:
        for gt in greedy_trades[:3]:
            evidence.append({
                "pattern": "fomo_entries",
                "sessionId": gt.get("sessionId"),
                "tradeId": gt.get("tradeId"),
                "detail": f"Entry made with emotionalState=greedy on {gt.get('asset')}"
            })
        patterns.append("fomo_entries")

    # Plan non-adherence evidence
    rated = [t for t in trades if t.get("planAdherence") is not None]
    if rated:
        avg = sum(t["planAdherence"] for t in rated) / len(rated)
        if avg < 2.5:
            low = [t for t in rated if t["planAdherence"] <= 2]
            for t in low[:3]:
                evidence.append({
                    "pattern": "plan_non_adherence",
                    "sessionId": t.get("sessionId"),
                    "tradeId": t.get("tradeId"),
                    "detail": f"planAdherence={t['planAdherence']}/5, rolling avg={avg:.2f}"
                })
            patterns.append("plan_non_adherence")

    # Session tilt evidence
    if closed:
        losses = [t for t in closed if
                  ((t.get("exitPrice", 0) - t.get("entryPrice", 0)) *
                   (1 if t.get("direction") == "long" else -1)) < 0]
        ratio = len(losses) / len(closed)
        if ratio > 0.6:
            evidence.append({
                "pattern": "session_tilt",
                "sessionId": closed[0].get("sessionId"),
                "tradeId": closed[0].get("tradeId"),
                "detail": f"{len(losses)}/{len(closed)} trades were losses (ratio={ratio:.2f})"
            })
            patterns.append("session_tilt")

    # Premature exit evidence
    premature = [t for t in closed if
                 t.get("planAdherence", 5) <= 2 and
                 ((t.get("exitPrice", 0) - t.get("entryPrice", 0)) *
                  (1 if t.get("direction") == "long" else -1)) > 0]
    if len(premature) >= 2:
        for t in premature[:2]:
            evidence.append({
                "pattern": "premature_exit",
                "sessionId": t.get("sessionId"),
                "tradeId": t.get("tradeId"),
                "detail": f"Profitable trade closed with low planAdherence={t.get('planAdherence')}"
            })
        patterns.append("premature_exit")

    # Time of day bias evidence
    from collections import Counter
    try:
        hours = [int(t["entryAt"][11:13]) for t in trades if t.get("entryAt")]
        hour_counts = Counter(hours)
        peak_hour, peak_count = hour_counts.most_common(1)[0]
        if peak_count / len(trades) > 0.4:
            evidence.append({
                "pattern": "time_of_day_bias",
                "sessionId": trades[0].get("sessionId"),
                "tradeId": trades[0].get("tradeId"),
                "detail": f"{peak_count}/{len(trades)} trades entered at hour {peak_hour:02d}:xx UTC"
            })
            patterns.append("time_of_day_bias")
    except Exception:
        pass

    # Position sizing inconsistency evidence
    quantities = [t.get("quantity", 0) for t in trades if t.get("quantity")]
    if quantities:
        avg_q = sum(quantities) / len(quantities)
        outliers = [q for q in quantities if abs(q - avg_q) > avg_q * 0.5]
        if len(outliers) >= 3:
            evidence.append({
                "pattern": "position_sizing_inconsistency",
                "sessionId": trades[0].get("sessionId"),
                "tradeId": trades[0].get("tradeId"),
                "detail": f"{len(outliers)} trades deviate >50% from avg position size {avg_q:.4f}"
            })
            patterns.append("position_sizing_inconsistency")

    return {
        "userId": user_id,
        "name": name,
        "groundTruthPathology": pathology,
        "detectedPatterns": list(set(patterns)),
        "evidence": evidence,
        "tradeCount": len(trades),
        "sessionCount": len(sessions),
        "peakWindow": _find_peak_window(trades),
    }

def _find_peak_window(trades: list) -> Optional[str]:
    if not trades:
        return None
    from collections import Counter
    try:
        hours = [int(t["entryAt"][11:13]) for t in trades if t.get("entryAt")]
        if not hours:
            return None
        peak_hour = Counter(hours).most_common(1)[0][0]
        return f"{peak_hour:02d}:00–{(peak_hour+1)%24:02d}:00 UTC"
    except Exception:
        return None