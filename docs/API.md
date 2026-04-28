# API

Base URL: `http://localhost:8050`

## Health

- `GET /healthz`
- `GET /readyz`

## Interview Kits

- `POST /api/v1/kits`
  - Creates a role-specific interview kit and question bank.
- `GET /api/v1/kits`
  - Lists all kits.

## Sessions

- `POST /api/v1/sessions`
  - Starts a candidate session from a kit.
- `GET /api/v1/sessions`
  - Lists sessions with status and recommendation metadata.

## Responses and Finalization

- `POST /api/v1/sessions/{session_id}/responses`
  - Adds a scored response event.
- `POST /api/v1/sessions/{session_id}/finalize`
  - Produces recommendation and final summary.
- `GET /api/v1/sessions/{session_id}/summary`
  - Retrieves summary for dashboard and audit use.
