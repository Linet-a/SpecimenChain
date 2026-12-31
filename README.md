# SpecimenChain API

Biological specimen lifecycle management REST API built with FastAPI.

## Current Status

**Stage 1 — API Foundations** (in-memory storage; database persistence arrives in Stage 2).

Implemented endpoints:
- `GET /api/v1/health/live` — application liveness check
- `POST /api/v1/specimens` — register a specimen (`201 Created`)
- `GET /api/v1/specimens/{specimen_id}` — retrieve a specimen (`200 OK` / `404 Not Found`)

See [docs/api/specimens-v1.md](docs/api/specimens-v1.md) for the Stage 1 specimen contract.

## Project Structure

```text
app/
  api/v1/          # FastAPI routers (HTTP layer)
  core/            # Environment-based configuration
  repositories/    # Storage layer (in-memory in Stage 1)
  schemas/         # Pydantic request/response models and enums
  services/        # Business logic and domain rules
  main.py          # Application factory and ASGI entrypoint
docs/api/          # API documentation
tests/             # Automated pytest suite
```

## Local Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic-settings pytest httpx
cp .env.example .env
```

## Run the Server

```bash
uvicorn app.main:app --reload
```

Interactive documentation is available at:
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/api/v1/openapi.json`

## Run Tests

```bash
pytest
```
