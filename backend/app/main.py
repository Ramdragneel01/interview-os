from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .middleware import HostAllowlistMiddleware, PayloadSizeLimitMiddleware, SecurityHeadersMiddleware
from .models import (
    InterviewKit,
    InterviewKitCreate,
    InterviewSession,
    ResponseCreate,
    ResponseRecord,
    SessionStartRequest,
    SessionSummary,
)
from .service import InterviewService
from .store import Store

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = Store(settings.db_path)
    app.state.service = InterviewService(store)
    yield


app = FastAPI(
    title="interview-os API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(HostAllowlistMiddleware, allowed_hosts=settings.allowed_hosts)
app.add_middleware(PayloadSizeLimitMiddleware, max_payload_bytes=settings.max_payload_bytes)
app.add_middleware(SecurityHeadersMiddleware, enable_hsts=settings.enable_hsts)


def get_service() -> InterviewService:
    return app.state.service


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/readyz")
def readyz(service: InterviewService = Depends(get_service)) -> dict[str, str]:
    _ = service.list_kits()
    return {"status": "ready"}


@app.post("/api/v1/kits", response_model=InterviewKit)
def create_kit(payload: InterviewKitCreate, service: InterviewService = Depends(get_service)) -> InterviewKit:
    return service.create_kit(payload)


@app.get("/api/v1/kits", response_model=list[InterviewKit])
def list_kits(service: InterviewService = Depends(get_service)) -> list[InterviewKit]:
    return service.list_kits()


@app.post("/api/v1/sessions", response_model=InterviewSession)
def start_session(
    payload: SessionStartRequest,
    service: InterviewService = Depends(get_service),
) -> InterviewSession:
    try:
        return service.start_session(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/sessions", response_model=list[InterviewSession])
def list_sessions(service: InterviewService = Depends(get_service)) -> list[InterviewSession]:
    return service.list_sessions()


@app.post("/api/v1/sessions/{session_id}/responses", response_model=ResponseRecord)
def add_response(
    session_id: int,
    payload: ResponseCreate,
    service: InterviewService = Depends(get_service),
) -> ResponseRecord:
    try:
        return service.add_response(session_id, payload)
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if detail in {"session not found", "kit not found"} else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/v1/sessions/{session_id}/finalize", response_model=SessionSummary)
def finalize_session(session_id: int, service: InterviewService = Depends(get_service)) -> SessionSummary:
    try:
        return service.finalize_session(session_id)
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if detail == "session not found" else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/api/v1/sessions/{session_id}/summary", response_model=SessionSummary)
def session_summary(session_id: int, service: InterviewService = Depends(get_service)) -> SessionSummary:
    try:
        return service.get_session_summary(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
