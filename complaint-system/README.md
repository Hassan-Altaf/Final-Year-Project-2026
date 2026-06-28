# AI Agent-Based Multi-Organization Complaint Management System

A guided conversational platform that registers public-utility complaints
(LESCO, WASA, SNGPL, LWMC) in English/Roman Urdu by text or voice — using RAG for
per-organization fields, exact location capture, official PDF generation,
priority scoring, duplicate/cluster detection, an authority map-dashboard, SLA
auto-escalation, and SMS/email notifications.

This repository is built **phase by phase**. **Phase 0** delivers the backend
foundation: the microservice skeletons, a shared library, and the local
developer tooling. (The React frontend foundation arrives in Phase 1.)

---

## Architecture

Python/FastAPI **microservices**, behind an **API gateway**, communicating over
REST (and, in later phases, WebSocket for chat + Redis pub/sub for async events).
Shared cross-cutting code lives in `libs/common` (`cs_common`). Each service runs
locally via Uvicorn on its own port. **No Docker** — everything runs natively.

| Service                 | Package                 | Port | Gateway prefix        | Responsibility (built later)                         |
|-------------------------|-------------------------|------|-----------------------|------------------------------------------------------|
| gateway                 | `gateway`               | 8000 | —                     | Single entry point; reverse-proxy + readiness        |
| auth-service            | `auth_service`          | 8001 | `/api/auth`           | JWT auth, RBAC, accounts                             |
| rag-service             | `rag_service`           | 8002 | `/api/rag`            | Knowledge base, embeddings, FAISS retrieval          |
| conversation-service    | `conversation_service`  | 8003 | `/api/conversation`   | Guided chatbot flow, WebSocket chat                  |
| complaint-service       | `complaint_service`     | 8004 | `/api/complaints`     | Complaint lifecycle, status history, PDF             |
| geo-priority-service    | `geo_priority_service`  | 8005 | `/api/geo`            | Location, priority scoring, duplicate/cluster        |
| notification-service    | `notification_service`  | 8006 | `/api/notifications`  | SMS/email, SLA escalation events                     |

```
complaint-system/
├─ libs/common/            # cs_common: config, logging, errors, health, app factory
├─ services/<name>/        # one FastAPI microservice each (own package, .env, tests)
├─ infra/sql/              # database bootstrap
├─ scripts/                # dev.py (cross-platform) + PowerShell scripts
└─ .env.example            # shared configuration template
```

---

## Prerequisites

| Tool          | Required | Notes |
|---------------|----------|-------|
| Python 3.11+  | yes      | Backend runtime |
| Node.js 18+   | Phase 1  | Frontend (not needed yet) |
| PostgreSQL    | yes      | Local instance; create the app DB with `initdb` below |
| Redis         | yes\*    | **Windows: install [Memurai](https://www.memurai.com/get-memurai)** (native, free). Or Redis on WSL2. |

\* Services boot without Postgres/Redis and report `degraded` on
`GET /health/ready` until both are available — so you can run Phase 0 immediately.

Run a prerequisite check any time:

```powershell
scripts\check-prereqs.ps1          # Windows
python scripts/dev.py check        # any OS
```

---

## Setup

```powershell
# Windows (PowerShell)
scripts\setup.ps1
```
```bash
# macOS / Linux (or Windows without PowerShell)
python scripts/dev.py setup
```

This creates a single shared virtualenv at `.venv`, installs `cs_common`
(editable) plus every service's dependencies and the test tooling, and copies the
`.env.example` files to `.env`.

### Create the database

PostgreSQL is already installed; create the application database, role and
per-service schemas (you'll be prompted for the `postgres` superuser password):

```powershell
python scripts/dev.py initdb
```

> The default app password is `cs_app_password` (see `infra/sql/01_init_database.sql`
> and `.env`). Change both for anything beyond local development.

---

## Run

```powershell
scripts\start.ps1                  # Windows: each service in its own window (reload)
```
```bash
python scripts/dev.py start --reload   # any OS: all services in one console
scripts\stop.ps1                       # Windows: stop everything
```

Then open:

- Gateway:       http://localhost:8000
- Gateway docs:  http://localhost:8000/docs
- Liveness:      http://localhost:8000/health
- Readiness:     http://localhost:8000/health/ready  *(aggregates all services)*
- Proxy example: http://localhost:8000/api/auth/health  *(→ auth-service)*

---

## Test

```bash
python scripts/dev.py test         # runs each service's test suite
```

---

## Notes for this machine

- **`psql` is not on PATH**, but PostgreSQL 17 is installed at
  `C:\Program Files\PostgreSQL\17`. The scripts auto-detect `psql` there.
- **Redis is not yet installed** — install **Memurai** (recommended) before the
  phases that use pub/sub; until then services simply report `degraded`.
- **OneDrive:** this project lives under a synced OneDrive folder. `.venv/` and
  (later) `node_modules/` are git-ignored, but OneDrive may still try to sync
  them. If you notice heavy syncing, pause OneDrive during installs or exclude
  this folder from sync.
