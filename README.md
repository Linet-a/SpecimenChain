# SpecimenChain API

An enterprise-oriented REST API for coordinating the registration, custody, transfer, laboratory processing, and chronological audit tracking of biological specimens across collection facilities and laboratories.

Built with **Python** and **FastAPI** using a **Modular Monolith** architecture and designed incrementally against the **SpecimenChain Technical Reference v1.4** baseline.

> **Current Status:** `Stage 1 — API Foundations` **COMPLETED** (in-memory storage; persistent database storage arrives in Stage 2).

---

## Table of Contents

- [Project Objectives](#project-objectives)
- [Architecture](#architecture)
- [Implementation Roadmap](#implementation-roadmap)
- [Tech Stack](#tech-stack)
- [Current API Endpoints (Stage 1)](#current-api-endpoints-stage-1)
- [Planned API Endpoints](#planned-api-endpoints)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Configuration](#configuration)
- [Testing](#testing)
- [Documentation & Governance](#documentation--governance)

---

## Project Objectives

- Register and retrieve biological specimens with server-assigned identifiers, lifecycle state, version, and UTC timestamps.
- Enforce authentication, role-based access control (`Collector`, `Custodian`, `Laboratory Operator`), facility-level permissions, and multi-tenant isolation.
- Manage atomic specimen transfer and custody workflows (`PENDING` → `ACCEPTED` / `CANCELLED` / `EXPIRED`).
- Protect state-changing operations with optimistic concurrency control (`ETag` / `If-Match`) and idempotency keys.
- Coordinate laboratory processing workflows and record immutable, append-only specimen audit histories.
- Run reliably in containers with automated testing, CI/CD, observability, and a clean foundation for future AI / MCP integrations.

---

## Architecture

SpecimenChain starts as a **Modular Monolith** — one deployable FastAPI backend with strict separation between layers:

```text
HTTP Request
   │
   ▼
app/api/v1/          Routing, request/response handling, HTTP status codes
   │
   ▼
app/services/        Business logic, lifecycle rules, server-assigned metadata
   │
   ▼
app/repositories/    Persistence layer (in-memory in Stage 1; SQLAlchemy in Stage 2)
```

### Key Principles

- **No business logic in route handlers** — routers delegate domain work to services via FastAPI dependency injection.
- **Strict schema validation** — request/response models inherit from `APIBaseModel` (`extra="forbid"`, whitespace trimming, assignment validation).
- **Explicit error semantics** — domain exceptions are translated at the HTTP boundary into accurate status codes.
- **Incremental engineering** — infrastructure (PostgreSQL, Redis, background workers, Docker) is introduced only when required by a stage.

---

## Implementation Roadmap

| Stage | Description | Status |
| --- | --- | --- |
| **1** | API Foundations (specimen registration, retrieval, validation, OpenAPI) | `COMPLETED` *(with provisional `SpecimenType` enum)* |
| **2** | Database Engineering (ERD, SQLAlchemy, Alembic, SQLite → PostgreSQL) | `NOT STARTED` |
| **3** | Authentication, Authorisation & Tenancy (JWT, RBAC, facility scoping) | `NOT STARTED` |
| **4** | Specimen Transfers & Custody (state machine, atomic custody updates) | `NOT STARTED` |
| **5** | Concurrency Control & Idempotency (`ETag`, `If-Match`, 409/412/428) | `NOT STARTED` |
| **6** | Laboratory Processing & Immutable Audit History (cursor pagination) | `NOT STARTED` |
| **7** | Reliability, 48h Expiration, Error Handling & Automated Testing | `NOT STARTED` |
| **8** | Production Readiness & Deployment (Docker, CI/CD, observability, backups) | `NOT STARTED` |
| **9** | Future Extension: Agentic AI & MCP Server | `NOT STARTED` |

---

## Tech Stack

| Layer | Active (Stage 1) | Planned (Stages 2–8) |
| --- | --- | --- |
| **Language** | Python 3.10+ | — |
| **API Framework** | FastAPI | — |
| **Validation & Config** | Pydantic v2, pydantic-settings | — |
| **ASGI Server** | Uvicorn | — |
| **Testing** | Pytest, HTTPX (`TestClient`) | Integration, security, concurrency & load testing |
| **Database & ORM** | In-memory repository (`app.state`) | SQLite (prototype), PostgreSQL (production), SQLAlchemy, Alembic |
| **Auth & Async** | — | JWT, password hashing, Redis, Celery (or equivalent) |
| **Ops & Docs** | OpenAPI / Swagger UI, Git / GitHub | Docker, Docker Compose, GitHub Actions, structured logging & metrics |

---

## Current API Endpoints (Stage 1)

Base path: `/api/v1`

| Method | Endpoint | Purpose | Status Codes |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health/live` | Application liveness check | `200` |
| `POST` | `/api/v1/specimens` | Register a new specimen | `201`, `422` |
| `GET` | `/api/v1/specimens/{specimen_id}` | Retrieve a specimen by UUID | `200`, `404`, `422` |

### Register a Specimen (`POST /api/v1/specimens`)

Request:

```json
{
  "type": "blood",
  "collection_facility": "COL-03"
}
```

Response (`201 Created`):

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "type": "blood",
  "collection_facility": "COL-03",
  "current_facility": "COL-03",
  "state": "REGISTERED",
  "version": 1,
  "created_at": "2026-12-31T10:35:00Z"
}
```

- **Protected / server-managed fields** (`id`, `current_facility`, `state`, `version`, `created_at`) and unknown fields are rejected with `422 Unprocessable Entity`.
- **Provisional `type` values:** `blood`, `urine`, `saliva`, `tissue`, `swab`, `other` *(awaiting reconciliation with Technical Reference v1.4)*.
- **Storage note:** Stage 1 stores specimens in memory per app instance (`app.state.specimen_repository`). Data resets when the server restarts until Stage 2 introduces persistent storage.

For the full Stage 1 contract, see [docs/api/specimens-v1.md](docs/api/specimens-v1.md).

---

## Planned API Endpoints

| Stage | Method | Endpoint | Purpose |
| --- | --- | --- | --- |
| 4 | `POST` | `/api/v1/specimens/{specimen_id}/transfers` | Initiate a specimen transfer |
| 4 | `POST` | `/api/v1/transfers/{transfer_id}/accept` | Accept a pending transfer |
| 4 | `POST` | `/api/v1/transfers/{transfer_id}/cancel` | Cancel a pending transfer |
| 6 | `POST` | `/api/v1/specimens/{specimen_id}/processing/start` | Start laboratory processing |
| 6 | `POST` | `/api/v1/specimens/{specimen_id}/processing/complete` | Complete laboratory processing |
| 6 | `GET` | `/api/v1/specimens/{specimen_id}/events` | Retrieve immutable audit events (cursor-paginated) |

---

## Project Structure

```text
SpecimenChain/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── health.py              # Liveness endpoint
│   │       ├── router.py              # Aggregates v1 routers
│   │       └── specimens.py           # Specimen HTTP endpoints
│   ├── core/
│   │   └── config.py                  # Pydantic Settings configuration
│   ├── repositories/
│   │   └── specimen_repository.py     # Stage 1 in-memory repository
│   ├── schemas/
│   │   ├── base.py                    # Shared APIBaseModel config
│   │   ├── enums.py                   # SpecimenState & provisional SpecimenType
│   │   └── specimen.py                # SpecimenCreate & SpecimenResponse
│   ├── services/
│   │   └── specimen_service.py        # Business logic & domain exceptions
│   └── main.py                        # FastAPI application factory (create_app)
├── docs/
│   └── api/
│       └── specimens-v1.md            # Stage 1 specimen API contract
├── tests/
│   ├── health_test.py                 # Health & OpenAPI tests
│   └── specimens_test.py              # Specimen CRUD & validation tests
├── .env.example                       # Environment variable template
├── .gitignore
├── AGENTS.md                          # Repository collaboration rules
└── README.md
```

---

## Getting Started

### Prerequisites

- Python `3.10+`
- Git

### Installation

```bash
git clone git@github.com:Linet-a/SpecimenChain.git
cd SpecimenChain

python3 -m venv .venv
source .venv/bin/activate

pip install fastapi uvicorn pydantic-settings pytest httpx
cp .env.example .env
```

### Run Locally

```bash
uvicorn app.main:app --reload
```

Once running:
- **Root info:** `http://127.0.0.1:8000/`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8000/api/v1/openapi.json`

---

## Configuration

Settings are loaded from environment variables (or `.env`) with the `SPECIMEN_CHAIN_` prefix (see [.env.example](.env.example)):

| Variable | Default | Description |
| --- | --- | --- |
| `SPECIMEN_CHAIN_APP_NAME` | `SpecimenChain API` | Service display name and OpenAPI title |
| `SPECIMEN_CHAIN_APP_VERSION` | `0.1.0` | API version exposed in root, health, and OpenAPI responses |
| `SPECIMEN_CHAIN_ENVIRONMENT` | `development` | Runtime environment identifier |
| `SPECIMEN_CHAIN_DEBUG` | `false` | Enables FastAPI debug mode when `true` |
| `SPECIMEN_CHAIN_API_V1_PREFIX` | `/api/v1` | URL prefix for version 1 routes and OpenAPI JSON |

---

## Testing

Run the automated test suite from the repository root:

```bash
pytest -v
```

Current Stage 1 coverage (**20 passing tests**):
- Liveness endpoint status and payload structure
- OpenAPI schema availability and registered routes
- Specimen registration (`201`), UUID generation, initial `REGISTERED` state, version `1`, `current_facility` assignment, UTC timestamp, and whitespace trimming
- Specimen retrieval (`200`) and unknown UUID handling (`404`)
- Validation errors (`422`) for malformed UUIDs, invalid `type`, missing/blank/oversized fields, and client-supplied protected or unknown fields

---

## Documentation & Governance

- **API Contract (Stage 1):** [docs/api/specimens-v1.md](docs/api/specimens-v1.md)
- **Collaboration Rules:** [AGENTS.md](AGENTS.md)
- **Specification Baseline:** SpecimenChain Technical Reference v1.4 *(any provisional choices made before reconciliation are documented explicitly rather than silently assumed)*
