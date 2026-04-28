# Architecture

## Overview

interview-os has two primary deployable services:

1. FastAPI backend for interview kit management, session flow, scoring, and recommendations.
2. React dashboard for operations staff and interviewers.

## Backend Modules

- API routes: `backend/app/main.py`
- Domain logic: `backend/app/service.py`
- Persistence and table management: `backend/app/store.py`
- Middleware safety controls: host allowlist, payload caps, security headers

## Frontend Modules

- UI shell and workflows: `frontend/src/App.tsx`
- HTTP client and models: `frontend/src/lib/api.ts`
- Shared UI components: `frontend/src/components`

## Data Model

- `kits`: role-specific interview templates and question banks.
- `sessions`: candidate sessions linked to kits.
- `responses`: scored answer records and rationale text.

## Deployment

- Compose stacks for local and production use.
- GitHub Actions for CI, release, and pages deployment.
