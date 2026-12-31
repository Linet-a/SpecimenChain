# SpecimenChain API v1 — Specimen Resource

## 1. Resource

Specimen

## 2. Base Path

`/api/v1`

## 3. Endpoints

### `POST /specimens`

Purpose: Register a new specimen.

Success: `201 Created`

Request body:

```json
{
  "type": "blood",
  "collection_facility": "COL-03"
}
```

Response body:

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

### `GET /specimens/{specimen_id}`

Purpose: Retrieve a registered specimen by UUID.

Success: `200 OK`

Error when not found: `404 Not Found`

## 4. Client-Provided Fields

- `type` — provisional allowed values: `blood`, `urine`, `saliva`, `tissue`, `swab`, `other`
- `collection_facility` — non-empty string (max 50 characters, trimmed)

Unknown or protected fields sent by clients are rejected with `422 Unprocessable Entity` (`extra="forbid"`).

## 5. Server-Managed Fields

- `id` — server-generated UUID v4
- `current_facility` — initialized to `collection_facility` on registration
- `state` — initialized to `REGISTERED`
- `version` — initialized to `1`
- `created_at` — server-generated UTC timestamp

## 6. Storage Scope (Stage 1)

Stage 1 uses an in-memory repository attached to the FastAPI application instance (`app.state.specimen_repository`). Data is not persisted across application restarts until Stage 2 introduces SQLAlchemy and PostgreSQL.

## 7. Error Status Codes

### Implemented in Stage 1
- `404 Not Found` — specimen ID does not exist
- `422 Unprocessable Entity` — invalid request body, invalid `type`, invalid UUID path parameter, or client-supplied protected/unknown fields

### Planned in Later Stages
- `400 Bad Request`
- `401 Unauthorized`
- `403 Forbidden`
- `409 Conflict`
- `412 Precondition Failed`
- `428 Precondition Required`
- `500 Internal Server Error`

## 8. Design Status

PROVISIONAL — awaiting reconciliation with the original SpecimenChain Technical Reference v1.4 specification (including the final `SpecimenType` value set and error response envelope).
