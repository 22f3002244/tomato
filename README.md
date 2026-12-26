# Tomato Dispatch

A minimal food-delivery dispatch backend built with Flask, SQLAlchemy, Redis, and Celery—featuring idempotent order creation, atomic rider offer acceptance, real-time SSE tracking, HMAC-signed payment webhooks, and AI-assisted order support.

---

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Copy `.env.example` to `.env`:


### 3. Seed demo users
```bash
python -m scripts.seed
```
---

## Running Locally

**Terminal 1 — Flask Dev Server**
```powershell
python -m flask --app run:app run --debug --host 0.0.0.0 --port 8000
```

**Terminal 2 — Celery Worker** (`--pool=solo` is required on Windows)
```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^\s*([^#][^=]*)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), 'Process') } }
python -m celery -A app.tasks.dispatch worker --pool=solo --loglevel=info
```

---

## Endpoints & Demo Accounts

| Resource | URL |
|---|---|
| Live Order Tracking UI | http://127.0.0.1:8000/ |
| Swagger API Docs | http://127.0.0.1:8000/docs |
| OpenAPI Spec | http://127.0.0.1:8000/openapi.json |

### Demo Accounts (local/dev only)
Created by `python -m scripts.seed` — login via `POST /api/auth/login` with password **`Test@1234`**:
- `customer@tomato.test`
- `restaurant@tomato.test`
- `rider@tomato.test`
- `admin@tomato.test`

---

## Testing

Run the end-to-end smoke test (uses `fakeredis` and an in-process worker):
```bash
pip install fakeredis
python tests/smoke_test.py
```

---

## Environment Variables (`.env.example`)

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLite or PostgreSQL (e.g., Neon) connection string | `sqlite:///tomato.db` |
| `REDIS_URL` | Celery broker, rider geo-locations, SSE pub/sub | `redis://localhost:6379/0` |
| `JWT_SECRET` | JWT signing secret (32+ characters) | — |
| `WEBHOOK_SECRET` | Payment webhook HMAC-SHA256 secret | — |
| `ENABLE_EVAL` | Set `1` to enable `/api/eval/actors` | `1` |
| `GROQ_API_KEY` | Optional Groq API key for `/api/support/ask` | — |
| `GROQ_MODEL` | Groq model for support replies | `openai/gpt-oss-120b` |
| `RADIUS_KM` | Rider dispatch search radius in km | `5` |

---

## Architecture & Design Notes

- **Double-assignment prevention:** One pending offer per order enforced by a partial unique index; offer acceptance executes three conditional updates inside a single transaction.
- **Late accept handling:** Offer expiry is checked in the `WHERE` clause, returning `409 Conflict` if expired.
- **Rider locations:** Stored in Redis `GEO` + 60s `TTL` (`alive:{id}`) with no SQL writes per ping.
- **Live tracking:** Server-Sent Events (SSE) at `/api/orders/:id/track` (accepts `Authorization: Bearer` header or `?token=`). Straight-line ETA assumes `5 m/s`.
- **AI support:** `/api/support/ask` uses Groq tool calling (`get_order_status`) and automatically falls back to rule-based responses (`source` field indicates which was used).

---

## Project Layout

```text
app/
  models/       SQLAlchemy models
  routes/       Flask blueprints (auth, orders, riders, payments, support, eval, web)
  services/     Tracking, ETA, and support helpers
  tasks/        Celery dispatch worker
  utils/        Auth, validation, and error handlers
  templates/    Jinja2 HTML templates (tracking UI, Swagger docs)
  static/       CSS & JS assets
scripts/        Database seed script
tests/          Smoke test
docs/           Project brief
```
