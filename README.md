# NevUp AI Engine — Track 2: System of AI Engine

Stateful trading psychology coach with verifiable memory, behavioral profiling, and streaming coaching.

## Stack
- **FastAPI** — API layer
- **Groq (llama-3.3-70b-versatile)** — LLM coaching, free tier
- **PostgreSQL** — persistent memory store (survives restarts)
- **SSE** — token-by-token streaming
- **scikit-learn** — evaluation harness

## Quick Start

```bash
cp .env.example .env         # add your GROQ_API_KEY
docker compose up --build
```

API available at `http://localhost:8000`  
Docs at `http://localhost:8000/docs`

## Environment Variables

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | From https://console.groq.com (free) |
| `JWT_SECRET` | Pre-filled with shared hackathon secret |
| `DATABASE_URL` | Auto-set by docker-compose |

## Key Endpoints

```bash
# Health
curl http://localhost:8000/health

# Store memory
curl -X PUT http://localhost:8000/memory/{userId}/sessions/{sessionId} \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"summary":"...","metrics":{...},"tags":["revenge_trading"]}'

# Get context
curl http://localhost:8000/memory/{userId}/context?relevantTo=revenge_trading \
  -H "Authorization: Bearer <token>"

# Audit hallucinations
curl -X POST http://localhost:8000/audit \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"response":"In session abc-123 you showed revenge trading."}'

# Stream coaching (SSE)
curl -N -X POST http://localhost:8000/session/events \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"userId":"...","sessionId":"...","events":[...]}'
```

## Run Evaluation Harness

```bash
python eval/harness.py
# outputs eval/report.json with precision/recall/F1 per pathology
```

## Run Tests

```bash
docker compose exec api pytest tests/ -v
```

## Generate a Test JWT

```bash
node -e "
const crypto = require('crypto');
const SECRET = '97791d4db2aa5f689c3cc39356ce35762f0a73aa70923039d8ef72a2840a1b02';
const b64 = s => Buffer.from(s).toString('base64').replace(/=/g,'').replace(/\+/g,'-').replace(/\//g,'_');
const now = Math.floor(Date.now()/1000);
const h = b64(JSON.stringify({alg:'HS256',typ:'JWT'}));
const p = b64(JSON.stringify({sub:'f412f236-4edc-47a2-8f54-8763a6ed2ce8',iat:now,exp:now+86400,role:'trader',name:'Alex Mercer'}));
const sig = crypto.createHmac('sha256',SECRET).update(h+'.'+p).digest('base64').replace(/=/g,'').replace(/\+/g,'-').replace(/\//g,'_');
console.log(h+'.'+p+'.'+sig);
"
```