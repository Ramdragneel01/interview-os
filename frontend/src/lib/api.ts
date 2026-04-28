export type QuestionItem = {
    prompt: string;
    competency: string;
    expected_signals: string[];
};

export type InterviewKit = {
    id: number;
    role: string;
    level: "junior" | "mid" | "senior" | "staff";
    focus_areas: string[];
    questions: QuestionItem[];
    created_at: string;
};

export type InterviewSession = {
    id: number;
    kit_id: number;
    candidate_name: string;
    interviewer: string;
    mode: "screen" | "onsite" | "system-design" | "behavioral";
    status: "active" | "finalized";
    started_at: string;
    finalized_at: string | null;
    average_score: number | null;
    recommendation: "hire" | "hold" | "no-hire" | null;
};

export type ResponseRecord = {
    id: number;
    session_id: number;
    question_index: number;
    answer_summary: string;
    communication_score: number;
    technical_score: number;
    problem_solving_score: number;
    concern_flags: string[];
    composite_score: number;
    created_at: string;
};

export type SessionSummary = {
    session: InterviewSession;
    response_count: number;
    average_score: number;
    recommendation: "hire" | "hold" | "no-hire";
    strengths: string[];
    risks: string[];
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8050";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        headers: {
            "Content-Type": "application/json",
            ...(init?.headers ?? {})
        },
        ...init
    });

    if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${response.status})`;
        throw new Error(detail);
    }

    return (await response.json()) as T;
}

export function createKit(payload: {
    role: string;
    level: "junior" | "mid" | "senior" | "staff";
    focus_areas: string[];
    questions: QuestionItem[];
}): Promise<InterviewKit> {
    return request<InterviewKit>("/api/v1/kits", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

export function listKits(): Promise<InterviewKit[]> {
    return request<InterviewKit[]>("/api/v1/kits");
}

export function startSession(payload: {
    kit_id: number;
    candidate_name: string;
    interviewer: string;
    mode: "screen" | "onsite" | "system-design" | "behavioral";
}): Promise<InterviewSession> {
    return request<InterviewSession>("/api/v1/sessions", {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

export function listSessions(): Promise<InterviewSession[]> {
    return request<InterviewSession[]>("/api/v1/sessions");
}

export function addResponse(
    sessionId: number,
    payload: {
        question_index: number;
        answer_summary: string;
        communication_score: number;
        technical_score: number;
        problem_solving_score: number;
        concern_flags: string[];
    }
): Promise<ResponseRecord> {
    return request<ResponseRecord>(`/api/v1/sessions/${sessionId}/responses`, {
        method: "POST",
        body: JSON.stringify(payload)
    });
}

export function finalizeSession(sessionId: number): Promise<SessionSummary> {
    return request<SessionSummary>(`/api/v1/sessions/${sessionId}/finalize`, {
        method: "POST"
    });
}

export function getSessionSummary(sessionId: number): Promise<SessionSummary> {
    return request<SessionSummary>(`/api/v1/sessions/${sessionId}/summary`);
}
