from __future__ import annotations

import importlib

from fastapi.testclient import TestClient
import pytest


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "interview_os_test.sqlite3"
    monkeypatch.setenv("INTERVIEW_OS_DB_PATH", str(db_path))

    import app.main as main_module

    importlib.reload(main_module)

    with TestClient(main_module.app) as test_client:
        yield test_client


def _create_kit(client: TestClient) -> int:
    response = client.post(
        "/api/v1/kits",
        json={
            "role": "Senior MLOps Engineer",
            "level": "senior",
            "focus_areas": ["mlops", "systems", "incident response"],
            "questions": [
                {
                    "prompt": "Describe a production outage you resolved in an ML pipeline.",
                    "competency": "incident management",
                    "expected_signals": ["ownership", "structured debugging", "postmortem quality"],
                },
                {
                    "prompt": "How do you design safe model deployment with rollback support?",
                    "competency": "deployment strategy",
                    "expected_signals": ["progressive rollout", "observability", "rollback criteria"],
                },
            ],
        },
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_full_interview_flow(client: TestClient) -> None:
    kit_id = _create_kit(client)

    session = client.post(
        "/api/v1/sessions",
        json={
            "kit_id": kit_id,
            "candidate_name": "Alicia Ramos",
            "interviewer": "rahul.p",
            "mode": "onsite",
        },
    )
    assert session.status_code == 200
    session_id = session.json()["id"]

    response_event = client.post(
        f"/api/v1/sessions/{session_id}/responses",
        json={
            "question_index": 0,
            "answer_summary": "Candidate described staged rollout, alert triage, and a retro with corrective actions.",
            "communication_score": 5,
            "technical_score": 4,
            "problem_solving_score": 4,
            "concern_flags": [],
        },
    )
    assert response_event.status_code == 200

    finalized = client.post(f"/api/v1/sessions/{session_id}/finalize")
    assert finalized.status_code == 200
    body = finalized.json()
    assert body["session"]["status"] == "finalized"
    assert body["recommendation"] in {"hire", "hold", "no-hire"}
    assert body["response_count"] == 1


def test_finalize_requires_response(client: TestClient) -> None:
    kit_id = _create_kit(client)

    session = client.post(
        "/api/v1/sessions",
        json={
            "kit_id": kit_id,
            "candidate_name": "Maya Lee",
            "interviewer": "samir.k",
            "mode": "screen",
        },
    )
    session_id = session.json()["id"]

    finalized = client.post(f"/api/v1/sessions/{session_id}/finalize")
    assert finalized.status_code == 400
    assert finalized.json()["detail"] == "session needs at least one response to finalize"


def test_response_question_index_bounds(client: TestClient) -> None:
    kit_id = _create_kit(client)

    session = client.post(
        "/api/v1/sessions",
        json={
            "kit_id": kit_id,
            "candidate_name": "Jules Patel",
            "interviewer": "nina.r",
            "mode": "behavioral",
        },
    )
    session_id = session.json()["id"]

    response_event = client.post(
        f"/api/v1/sessions/{session_id}/responses",
        json={
            "question_index": 8,
            "answer_summary": "Candidate provided high-level response only.",
            "communication_score": 3,
            "technical_score": 2,
            "problem_solving_score": 2,
            "concern_flags": ["lack_of_detail"],
        },
    )
    assert response_event.status_code == 400
    assert response_event.json()["detail"] == "question_index out of range"
