from __future__ import annotations

from collections import Counter

from .models import ResponseCreate, SessionSummary
from .store import Store


class InterviewService:
    def __init__(self, store: Store):
        self.store = store

    def create_kit(self, payload):
        return self.store.create_kit(payload)

    def list_kits(self):
        return self.store.list_kits()

    def start_session(self, payload):
        if self.store.get_kit(payload.kit_id) is None:
            raise ValueError("kit not found")
        return self.store.start_session(payload)

    def list_sessions(self):
        return self.store.list_sessions()

    def add_response(self, session_id: int, payload: ResponseCreate):
        session = self.store.get_session(session_id)
        if session is None:
            raise ValueError("session not found")
        if session.status != "active":
            raise PermissionError("session is finalized")

        kit = self.store.get_kit(session.kit_id)
        if kit is None:
            raise ValueError("kit not found")
        if payload.question_index >= len(kit.questions):
            raise ValueError("question_index out of range")

        composite_score = round(
            (
                payload.communication_score
                + payload.technical_score
                + payload.problem_solving_score
            )
            / 3,
            2,
        )
        return self.store.add_response(session_id, payload, composite_score)

    def finalize_session(self, session_id: int) -> SessionSummary:
        session = self.store.get_session(session_id)
        if session is None:
            raise ValueError("session not found")
        if session.status != "active":
            raise PermissionError("session already finalized")

        responses = self.store.list_responses(session_id)
        if len(responses) == 0:
            raise ValueError("session needs at least one response to finalize")

        avg_score = round(sum(item.composite_score for item in responses) / len(responses), 2)
        concern_count = sum(len(item.concern_flags) for item in responses)

        if avg_score >= 4.2 and concern_count <= 1:
            recommendation = "hire"
        elif avg_score >= 3.2:
            recommendation = "hold"
        else:
            recommendation = "no-hire"

        communication_avg = round(sum(item.communication_score for item in responses) / len(responses), 2)
        technical_avg = round(sum(item.technical_score for item in responses) / len(responses), 2)
        problem_solving_avg = round(sum(item.problem_solving_score for item in responses) / len(responses), 2)

        strengths: list[str] = []
        risks: list[str] = []

        if communication_avg >= 4:
            strengths.append("Strong communication clarity")
        elif communication_avg < 3:
            risks.append("Communication clarity below expected bar")

        if technical_avg >= 4:
            strengths.append("Technical correctness is strong")
        elif technical_avg < 3:
            risks.append("Technical depth needs improvement")

        if problem_solving_avg >= 4:
            strengths.append("Problem solving approach is effective")
        elif problem_solving_avg < 3:
            risks.append("Problem solving approach lacks structure")

        all_flags = [flag for item in responses for flag in item.concern_flags]
        if all_flags:
            most_common = Counter(all_flags).most_common(2)
            for flag, count in most_common:
                risks.append(f"Concern observed: {flag} ({count}x)")

        finalized = self.store.finalize_session(session_id, avg_score, recommendation)

        return SessionSummary(
            session=finalized,
            response_count=len(responses),
            average_score=avg_score,
            recommendation=recommendation,
            strengths=strengths,
            risks=risks,
        )

    def get_session_summary(self, session_id: int) -> SessionSummary:
        session = self.store.get_session(session_id)
        if session is None:
            raise ValueError("session not found")

        responses = self.store.list_responses(session_id)
        if len(responses) == 0:
            average_score = 0.0
            recommendation = "hold"
        else:
            average_score = round(sum(item.composite_score for item in responses) / len(responses), 2)
            recommendation = session.recommendation or "hold"

        return SessionSummary(
            session=session,
            response_count=len(responses),
            average_score=average_score,
            recommendation=recommendation,
            strengths=[],
            risks=[],
        )
