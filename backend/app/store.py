from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import sqlite3

from .models import (
    InterviewKit,
    InterviewKitCreate,
    InterviewSession,
    QuestionItem,
    ResponseCreate,
    ResponseRecord,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, db_path: str):
        self.db_path = db_path
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        self._ensure_tables()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_tables(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS kits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    level TEXT NOT NULL,
                    focus_areas_json TEXT NOT NULL,
                    questions_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kit_id INTEGER NOT NULL,
                    candidate_name TEXT NOT NULL,
                    interviewer TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finalized_at TEXT,
                    average_score REAL,
                    recommendation TEXT,
                    FOREIGN KEY(kit_id) REFERENCES kits(id)
                );

                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    question_index INTEGER NOT NULL,
                    answer_summary TEXT NOT NULL,
                    communication_score INTEGER NOT NULL,
                    technical_score INTEGER NOT NULL,
                    problem_solving_score INTEGER NOT NULL,
                    concern_flags_json TEXT NOT NULL,
                    composite_score REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );
                """
            )

    def create_kit(self, payload: InterviewKitCreate) -> InterviewKit:
        now = _now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO kits (role, level, focus_areas_json, questions_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.role,
                    payload.level,
                    json.dumps(payload.focus_areas),
                    payload.model_dump_json(include={"questions"}),
                    now,
                ),
            )
            kit_id = int(cursor.lastrowid)
        kit = self.get_kit(kit_id)
        if kit is None:
            raise RuntimeError("failed to create kit")
        return kit

    def list_kits(self) -> list[InterviewKit]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM kits ORDER BY id DESC").fetchall()
        return [self._to_kit(row) for row in rows]

    def get_kit(self, kit_id: int) -> InterviewKit | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM kits WHERE id = ?", (kit_id,)).fetchone()
        if row is None:
            return None
        return self._to_kit(row)

    def start_session(self, payload) -> InterviewSession:
        now = _now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO sessions (
                    kit_id, candidate_name, interviewer, mode,
                    status, started_at, finalized_at, average_score, recommendation
                )
                VALUES (?, ?, ?, ?, ?, ?, NULL, NULL, NULL)
                """,
                (
                    payload.kit_id,
                    payload.candidate_name,
                    payload.interviewer,
                    payload.mode,
                    "active",
                    now,
                ),
            )
            session_id = int(cursor.lastrowid)
        session = self.get_session(session_id)
        if session is None:
            raise RuntimeError("failed to start session")
        return session

    def get_session(self, session_id: int) -> InterviewSession | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            return None
        return self._to_session(row)

    def list_sessions(self) -> list[InterviewSession]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM sessions ORDER BY id DESC").fetchall()
        return [self._to_session(row) for row in rows]

    def add_response(self, session_id: int, payload: ResponseCreate, composite_score: float) -> ResponseRecord:
        now = _now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO responses (
                    session_id, question_index, answer_summary,
                    communication_score, technical_score, problem_solving_score,
                    concern_flags_json, composite_score, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    payload.question_index,
                    payload.answer_summary,
                    payload.communication_score,
                    payload.technical_score,
                    payload.problem_solving_score,
                    json.dumps(payload.concern_flags),
                    composite_score,
                    now,
                ),
            )
            response_id = int(cursor.lastrowid)
        return ResponseRecord(
            id=response_id,
            session_id=session_id,
            question_index=payload.question_index,
            answer_summary=payload.answer_summary,
            communication_score=payload.communication_score,
            technical_score=payload.technical_score,
            problem_solving_score=payload.problem_solving_score,
            concern_flags=payload.concern_flags,
            composite_score=composite_score,
            created_at=now,
        )

    def list_responses(self, session_id: int) -> list[ResponseRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM responses WHERE session_id = ? ORDER BY id ASC",
                (session_id,),
            ).fetchall()

        output: list[ResponseRecord] = []
        for row in rows:
            output.append(
                ResponseRecord(
                    id=int(row["id"]),
                    session_id=int(row["session_id"]),
                    question_index=int(row["question_index"]),
                    answer_summary=str(row["answer_summary"]),
                    communication_score=int(row["communication_score"]),
                    technical_score=int(row["technical_score"]),
                    problem_solving_score=int(row["problem_solving_score"]),
                    concern_flags=[str(item) for item in json.loads(str(row["concern_flags_json"]))],
                    composite_score=float(row["composite_score"]),
                    created_at=str(row["created_at"]),
                )
            )
        return output

    def finalize_session(self, session_id: int, average_score: float, recommendation: str) -> InterviewSession:
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                SET status = ?, finalized_at = ?, average_score = ?, recommendation = ?
                WHERE id = ?
                """,
                ("finalized", now, average_score, recommendation, session_id),
            )
        session = self.get_session(session_id)
        if session is None:
            raise RuntimeError("failed to finalize session")
        return session

    @staticmethod
    def _to_kit(row: sqlite3.Row) -> InterviewKit:
        questions_payload = json.loads(str(row["questions_json"]))
        questions = [QuestionItem(**item) for item in questions_payload.get("questions", [])]
        return InterviewKit(
            id=int(row["id"]),
            role=str(row["role"]),
            level=str(row["level"]),
            focus_areas=[str(item) for item in json.loads(str(row["focus_areas_json"]))],
            questions=questions,
            created_at=str(row["created_at"]),
        )

    @staticmethod
    def _to_session(row: sqlite3.Row) -> InterviewSession:
        recommendation_raw = row["recommendation"]
        return InterviewSession(
            id=int(row["id"]),
            kit_id=int(row["kit_id"]),
            candidate_name=str(row["candidate_name"]),
            interviewer=str(row["interviewer"]),
            mode=str(row["mode"]),
            status=str(row["status"]),
            started_at=str(row["started_at"]),
            finalized_at=str(row["finalized_at"]) if row["finalized_at"] else None,
            average_score=float(row["average_score"]) if row["average_score"] is not None else None,
            recommendation=str(recommendation_raw) if recommendation_raw else None,
        )
