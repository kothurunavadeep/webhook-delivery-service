# Relay: a webhook delivery platform

Send an event to Relay once. Relay delivers it to every subscribed endpoint, **signed, retried with exponential backoff, and logged**, and gives you a dashboard to see what happened and replay failures.

Think of a small Svix / Hookdeck. Full stack: **React + FastAPI + PostgreSQL + Redis/Celery**.

```
                       ┌────────────────────────┐
 Your app ─ POST /events (X-API-Key) ─►│  FastAPI  (auth, validation,   │──► PostgreSQL
                       │  idempotency, rate limit)      │    users, endpoints, events,
                       └───────────┬────────────┘    deliveries, attempts
                          202 Accepted│ enqueue
                                      ▼
                                   Redis ◄── Celery beat (requeues lost tasks)
                                      │
                                      ▼
                              Celery workers ── HMAC-signed POST ──► subscriber URLs
                                      ▲                                     │
 React dashboard ── JWT ──► FastAPI ──┴──── logs every attempt ◄────────────┘
```

## Features
- **Async ingestion:** `POST /api/v1/events` returns `202` immediately; delivery happens in background workers.
- **Retries with exponential backoff:** 1m, 5m, 30m, 2h (configurable), then dead-letter (`dead` status).
- **HMAC-SHA256 signatures:** `X-Relay-Signature: v1=<hmac of "timestamp.body">` plus `X-Relay-Timestamp`, so receivers can verify authenticity and reject replays.
- **Idempotency keys:** the same `idempotency_key` never creates a second event (DB unique constraint handles races).
- **Rate limiting:** per-user fixed window in Redis (fails open if Redis is down).
- **Delivery logs and manual replay:** status code, latency, error and response snippet for each attempt.
- **Auto-disable:** an endpoint that fails N times in a row is disabled, and the dashboard shows why.
- **SSRF protection:** endpoint URLs that resolve to private/loopback/link-local addresses are rejected (at creation and again at send time).
- **Outbox safety net:** if the broker is down when an event arrives, rows stay `pending` and a Celery beat task re-enqueues them.
- **Multi-tenant:** every query is scoped to the authenticated user.

## Run locally
```bash
docker compose up --build
```
| Service | URL |
|---|---|
| Dashboard | http://localhost:5173 |
| API docs (Swagger) | http://localhost:8000/docs |
| Demo receiver | `http://receiver:9000/hook` |

Try it:
1. Register in the dashboard, then create an **API key**.
2. Add an endpoint with URL `http://receiver:9000/hook`. The demo receiver fails 30% of requests on purpose.
3. Send a test event from **Events**, then watch **Deliveries**: failed attempts show red squares and retry on the backoff schedule.

Without Docker: run Postgres and Redis, copy `backend/.env.example` to `backend/.env`, then
```bash
cd backend && pip install -r requirements.txt && alembic upgrade head
uvicorn app.main:app --reload                                   # API
celery -A app.workers.celery_app worker -B --loglevel=info      # worker + beat
cd ../frontend && npm install && npm run dev                    # dashboard
```

## Tests and load test
```bash
cd backend && pytest -q
API_KEY=rly_xxx locust -f scripts/loadtest.py --host http://localhost:8000   # pip install locust
```
Tests cover auth, tenant isolation, fan-out by event type, idempotency, signature correctness, retry then dead-letter, and auto-disable. They use SQLite and stub out Redis/Celery.

## Deploy (Render)
1. Push this repo to GitHub.
2. Render dashboard: **New > Blueprint**, select the repo. `render.yaml` creates Postgres, Redis (Key Value), the API and the static dashboard.
3. Set `CORS_ORIGINS` (on the API) to the dashboard URL and `VITE_API_URL` (on the dashboard) to the API URL, then redeploy the dashboard.
4. Free tier has no background-worker service, so the API container runs the Celery worker and beat itself (`RUN_WORKER_IN_PROCESS=true`). Free instances also sleep when idle and free databases may expire, so check Render's current free-tier limits. For real use, split the worker into its own service.

## Verifying a webhook (receiver side)
```python
import hmac, hashlib, time
def verify(secret, headers, raw_body: str) -> bool:
    ts = headers["X-Relay-Timestamp"]
    expected = "v1=" + hmac.new(secret.encode(), f"{ts}.{raw_body}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, headers["X-Relay-Signature"]) and abs(time.time() - int(ts)) < 300
```

## Design decisions (good interview material)
- **At-least-once delivery.** Exactly-once over HTTP is not achievable, so Relay guarantees at-least-once and gives receivers `X-Relay-Delivery-Id` to dedupe.
- **Commit before enqueue.** Workers must never receive an ID for a row that is not committed yet. If enqueueing fails, the outbox sweeper recovers it.
- **`acks_late` + long visibility timeout.** A crashed worker's task is redelivered, and Redis' default 1h visibility timeout would re-run 2h-delayed retries early, so it is raised to 4h.
- **Sync SQLAlchemy.** Celery workers are synchronous and FastAPI runs sync endpoints in a threadpool, so one simple session model serves both. The ingestion path is I/O-light (a few indexed inserts).
- **Indexes.** `(endpoint_id, created_at)` serves per-endpoint history, `status` serves dead-letter and retry queries, `(user_id, created_at)` on events serves the dashboard list, and a unique `(user_id, idempotency_key)` enforces dedupe.
- **API keys are SHA-256 hashed**, not bcrypt: they are 256-bit random values, so slow hashing adds latency without adding security. Passwords use bcrypt.
- **Known trade-offs:** fixed-window rate limiting allows bursts at window edges (a sliding window or token bucket would be smoother), and endpoint secrets are stored in plaintext because Relay must sign with them (encrypting at rest with a KMS key is the next step).

## Project layout
```
backend/   FastAPI app, models, Celery tasks, Alembic migrations, tests, scripts
frontend/  React + Vite + Tailwind dashboard (Overview, Endpoints, Events, Deliveries, API keys)
render.yaml  docker-compose.yml  .github/workflows/ci.yml
```

## Resume bullet
> Built a full-stack webhook delivery platform (React, FastAPI, PostgreSQL, Redis/Celery) with async event processing, exponential-backoff retries and dead-lettering, HMAC-signed payloads, idempotency keys, per-key rate limiting and SSRF protection; shipped with Docker, GitHub Actions CI and a monitoring dashboard with replay.

Add a throughput number only after measuring it with the Locust script.
