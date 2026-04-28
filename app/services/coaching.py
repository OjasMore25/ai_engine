from groq import Groq
import os
import json

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

async def stream_coaching(user_id: str, events, signals: list):
    trade_summaries = []
    for e in events[-5:]:  # last 5 trades for context
        trade_summaries.append(
            f"- {e.asset} {e.direction} | emotional state: {e.emotionalState} "
            f"| plan adherence: {e.planAdherence}/5 | sessionId: {e.sessionId} | tradeId: {e.tradeId}"
        )

    signals_text = ", ".join(signals) if signals else "none detected"
    trades_text = "\n".join(trade_summaries) if trade_summaries else "No trades provided."

    prompt = f"""You are NevUp, a trading psychology coach. A trader (userId: {user_id}) just completed a session.

Detected behavioral signals: {signals_text}

Recent trades:
{trades_text}

Provide a concise, empathetic coaching message (3-4 sentences). 
IMPORTANT: When referencing specific trades or sessions, always cite the exact sessionId and tradeId from the data above.
Do not invent session or trade IDs that are not in the data above."""

    stream = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        stream=True,
        max_tokens=300,
    )

    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta