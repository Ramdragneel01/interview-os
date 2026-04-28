from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class QuestionItem(BaseModel):
    prompt: str = Field(min_length=8, max_length=500)
    competency: str = Field(min_length=2, max_length=80)
    expected_signals: list[str] = Field(default_factory=list)


class InterviewKitCreate(BaseModel):
    role: str = Field(min_length=2, max_length=120)
    level: Literal["junior", "mid", "senior", "staff"]
    focus_areas: list[str] = Field(default_factory=list)
    questions: list[QuestionItem] = Field(min_length=1, max_length=30)


class InterviewKit(BaseModel):
    id: int
    role: str
    level: Literal["junior", "mid", "senior", "staff"]
    focus_areas: list[str]
    questions: list[QuestionItem]
    created_at: str


class SessionStartRequest(BaseModel):
    kit_id: int = Field(ge=1)
    candidate_name: str = Field(min_length=2, max_length=120)
    interviewer: str = Field(min_length=2, max_length=120)
    mode: Literal["screen", "onsite", "system-design", "behavioral"]


class InterviewSession(BaseModel):
    id: int
    kit_id: int
    candidate_name: str
    interviewer: str
    mode: Literal["screen", "onsite", "system-design", "behavioral"]
    status: Literal["active", "finalized"]
    started_at: str
    finalized_at: str | None
    average_score: float | None
    recommendation: Literal["hire", "hold", "no-hire"] | None


class ResponseCreate(BaseModel):
    question_index: int = Field(ge=0)
    answer_summary: str = Field(min_length=8, max_length=3000)
    communication_score: int = Field(ge=1, le=5)
    technical_score: int = Field(ge=1, le=5)
    problem_solving_score: int = Field(ge=1, le=5)
    concern_flags: list[str] = Field(default_factory=list)


class ResponseRecord(BaseModel):
    id: int
    session_id: int
    question_index: int
    answer_summary: str
    communication_score: int
    technical_score: int
    problem_solving_score: int
    concern_flags: list[str]
    composite_score: float
    created_at: str


class SessionSummary(BaseModel):
    session: InterviewSession
    response_count: int
    average_score: float
    recommendation: Literal["hire", "hold", "no-hire"]
    strengths: list[str]
    risks: list[str]
