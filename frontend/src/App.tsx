import { useEffect, useMemo, useState } from "react";

import { MetricCard } from "./components/MetricCard";
import { SessionBadge } from "./components/SessionBadge";
import {
    InterviewKit,
    InterviewSession,
    SessionSummary,
    addResponse,
    createKit,
    finalizeSession,
    getSessionSummary,
    listKits,
    listSessions,
    startSession
} from "./lib/api";

const defaultQuestions = [
    {
        prompt: "Describe a production incident where model quality degraded and how you mitigated it.",
        competency: "incident response",
        expected_signals: ["monitoring", "triage", "rollback", "follow-up"]
    },
    {
        prompt: "How do you design deployment safety checks for model-serving changes?",
        competency: "release engineering",
        expected_signals: ["canary", "gates", "observability", "abort criteria"]
    }
];

export default function App() {
    const [kits, setKits] = useState<InterviewKit[]>([]);
    const [sessions, setSessions] = useState<InterviewSession[]>([]);
    const [selectedKitId, setSelectedKitId] = useState<number | null>(null);
    const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
    const [summary, setSummary] = useState<SessionSummary | null>(null);

    const [role, setRole] = useState("Senior MLOps Engineer");
    const [level, setLevel] = useState<"junior" | "mid" | "senior" | "staff">("senior");
    const [focusAreas, setFocusAreas] = useState("mlops, systems, incident response");
    const [questionsText, setQuestionsText] = useState(JSON.stringify(defaultQuestions, null, 2));

    const [candidateName, setCandidateName] = useState("Alicia Ramos");
    const [interviewer, setInterviewer] = useState("rahul.p");
    const [mode, setMode] = useState<"screen" | "onsite" | "system-design" | "behavioral">("onsite");

    const [questionIndex, setQuestionIndex] = useState(0);
    const [answerSummary, setAnswerSummary] = useState(
        "Candidate explained clear outage triage and safe rollback execution with measurable checkpoints."
    );
    const [communicationScore, setCommunicationScore] = useState(4);
    const [technicalScore, setTechnicalScore] = useState(4);
    const [problemSolvingScore, setProblemSolvingScore] = useState(5);
    const [concernFlagsText, setConcernFlagsText] = useState("");

    const [busy, setBusy] = useState(false);
    const [message, setMessage] = useState("Ready");
    const [error, setError] = useState<string | null>(null);

    async function refreshData(): Promise<void> {
        const [kitItems, sessionItems] = await Promise.all([listKits(), listSessions()]);
        setKits(kitItems);
        setSessions(sessionItems);

        const kitSelection = selectedKitId ?? kitItems[0]?.id ?? null;
        setSelectedKitId(kitSelection);

        const sessionSelection = selectedSessionId ?? sessionItems[0]?.id ?? null;
        setSelectedSessionId(sessionSelection);

        if (sessionSelection != null) {
            const loadedSummary = await getSessionSummary(sessionSelection);
            setSummary(loadedSummary);
        } else {
            setSummary(null);
        }
    }

    useEffect(() => {
        refreshData().catch((err: unknown) => {
            setError(err instanceof Error ? err.message : "Failed to load initial data");
        });
    }, []);

    const metrics = useMemo(() => {
        const finalized = sessions.filter((session) => session.status === "finalized").length;
        const active = sessions.filter((session) => session.status === "active").length;
        const hireRecs = sessions.filter((session) => session.recommendation === "hire").length;
        return {
            totalKits: kits.length,
            totalSessions: sessions.length,
            active,
            finalized,
            hireRecs
        };
    }, [kits, sessions]);

    async function onCreateKit() {
        setBusy(true);
        setError(null);

        try {
            const parsedQuestions = JSON.parse(questionsText) as {
                prompt: string;
                competency: string;
                expected_signals: string[];
            }[];
            const parsedFocusAreas = focusAreas
                .split(",")
                .map((item) => item.trim())
                .filter(Boolean);

            const created = await createKit({
                role,
                level,
                focus_areas: parsedFocusAreas,
                questions: parsedQuestions
            });
            setSelectedKitId(created.id);
            setMessage("Interview kit created");
            await refreshData();
        } catch (err: unknown) {
            setError(err instanceof Error ? err.message : "Failed to create kit");
        } finally {
            setBusy(false);
        }
    }

    async function onStartSession() {
        if (selectedKitId == null) {
            setError("Create or select a kit first");
            return;
        }

        setBusy(true);
        setError(null);

        try {
            const session = await startSession({
                kit_id: selectedKitId,
                candidate_name: candidateName,
                interviewer,
                mode
            });
            setSelectedSessionId(session.id);
            setMessage("Session started");
            await refreshData();
        } catch (err: unknown) {
            setError(err instanceof Error ? err.message : "Failed to start session");
        } finally {
            setBusy(false);
        }
    }

    async function onAddResponse() {
        if (selectedSessionId == null) {
            setError("Select a session first");
            return;
        }

        setBusy(true);
        setError(null);

        try {
            const concernFlags = concernFlagsText
                .split(",")
                .map((item) => item.trim())
                .filter(Boolean);

            await addResponse(selectedSessionId, {
                question_index: questionIndex,
                answer_summary: answerSummary,
                communication_score: communicationScore,
                technical_score: technicalScore,
                problem_solving_score: problemSolvingScore,
                concern_flags: concernFlags
            });
            setMessage("Response recorded");
            await refreshData();
        } catch (err: unknown) {
            setError(err instanceof Error ? err.message : "Failed to add response");
        } finally {
            setBusy(false);
        }
    }

    async function onFinalizeSession() {
        if (selectedSessionId == null) {
            setError("Select a session first");
            return;
        }

        setBusy(true);
        setError(null);

        try {
            const finalized = await finalizeSession(selectedSessionId);
            setSummary(finalized);
            setMessage("Session finalized");
            await refreshData();
        } catch (err: unknown) {
            setError(err instanceof Error ? err.message : "Failed to finalize session");
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="app-shell">
            <header className="hero">
                <h1>interview-os</h1>
                <p>Run structured interviews with reusable kits, rubric scoring, and recommendation output.</p>
            </header>

            <section className="metrics-grid" aria-label="Platform Metrics">
                <MetricCard label="Interview Kits" value={String(metrics.totalKits)} note="Reusable role playbooks" />
                <MetricCard label="Sessions" value={String(metrics.totalSessions)} note="Candidate interviews tracked" />
                <MetricCard label="Active" value={String(metrics.active)} note="In-progress interview loops" />
                <MetricCard label="Finalized" value={String(metrics.finalized)} note="Decision-ready sessions" />
                <MetricCard label="Hire Recs" value={String(metrics.hireRecs)} note="Top recommendation count" />
            </section>

            <section className="panel" aria-label="Create Interview Kit">
                <h2>Create Interview Kit</h2>
                <div className="form-grid">
                    <label>
                        Role
                        <input value={role} onChange={(event) => setRole(event.target.value)} />
                    </label>

                    <label>
                        Level
                        <select value={level} onChange={(event) => setLevel(event.target.value as typeof level)}>
                            <option value="junior">junior</option>
                            <option value="mid">mid</option>
                            <option value="senior">senior</option>
                            <option value="staff">staff</option>
                        </select>
                    </label>

                    <label>
                        Focus Areas (CSV)
                        <input value={focusAreas} onChange={(event) => setFocusAreas(event.target.value)} />
                    </label>
                </div>

                <label>
                    Questions (JSON)
                    <textarea value={questionsText} onChange={(event) => setQuestionsText(event.target.value)} rows={11} />
                </label>

                <button disabled={busy} onClick={onCreateKit}>
                    {busy ? "Working..." : "Create Kit"}
                </button>
            </section>

            <section className="panel" aria-label="Session Operations">
                <h2>Session Operations</h2>

                <div className="form-grid">
                    <label>
                        Select Kit
                        <select
                            value={selectedKitId ?? ""}
                            onChange={(event) => setSelectedKitId(Number(event.target.value))}
                        >
                            <option value="" disabled>
                                Choose kit
                            </option>
                            {kits.map((kit) => (
                                <option key={kit.id} value={kit.id}>
                                    #{kit.id} {kit.role} ({kit.level})
                                </option>
                            ))}
                        </select>
                    </label>

                    <label>
                        Candidate
                        <input value={candidateName} onChange={(event) => setCandidateName(event.target.value)} />
                    </label>

                    <label>
                        Interviewer
                        <input value={interviewer} onChange={(event) => setInterviewer(event.target.value)} />
                    </label>

                    <label>
                        Mode
                        <select value={mode} onChange={(event) => setMode(event.target.value as typeof mode)}>
                            <option value="screen">screen</option>
                            <option value="onsite">onsite</option>
                            <option value="system-design">system-design</option>
                            <option value="behavioral">behavioral</option>
                        </select>
                    </label>
                </div>

                <button disabled={busy || selectedKitId == null} onClick={onStartSession}>
                    Start Session
                </button>

                <div className="form-grid">
                    <label>
                        Select Session
                        <select
                            value={selectedSessionId ?? ""}
                            onChange={(event) => setSelectedSessionId(Number(event.target.value))}
                        >
                            <option value="" disabled>
                                Choose session
                            </option>
                            {sessions.map((session) => (
                                <option key={session.id} value={session.id}>
                                    #{session.id} {session.candidate_name} ({session.status})
                                </option>
                            ))}
                        </select>
                    </label>

                    <label>
                        Question Index
                        <input
                            type="number"
                            min={0}
                            value={questionIndex}
                            onChange={(event) => setQuestionIndex(Number(event.target.value))}
                        />
                    </label>

                    <label>
                        Communication Score
                        <input
                            type="number"
                            min={1}
                            max={5}
                            value={communicationScore}
                            onChange={(event) => setCommunicationScore(Number(event.target.value))}
                        />
                    </label>

                    <label>
                        Technical Score
                        <input
                            type="number"
                            min={1}
                            max={5}
                            value={technicalScore}
                            onChange={(event) => setTechnicalScore(Number(event.target.value))}
                        />
                    </label>

                    <label>
                        Problem Solving Score
                        <input
                            type="number"
                            min={1}
                            max={5}
                            value={problemSolvingScore}
                            onChange={(event) => setProblemSolvingScore(Number(event.target.value))}
                        />
                    </label>

                    <label>
                        Concern Flags (CSV)
                        <input
                            value={concernFlagsText}
                            onChange={(event) => setConcernFlagsText(event.target.value)}
                        />
                    </label>
                </div>

                <label>
                    Answer Summary
                    <textarea value={answerSummary} onChange={(event) => setAnswerSummary(event.target.value)} rows={6} />
                </label>

                <div className="button-row">
                    <button disabled={busy || selectedSessionId == null} onClick={onAddResponse}>
                        Add Response
                    </button>
                    <button disabled={busy || selectedSessionId == null} onClick={onFinalizeSession}>
                        Finalize Session
                    </button>
                </div>
            </section>

            {summary && (
                <section className="panel" aria-label="Session Summary">
                    <h2>Session Summary</h2>
                    <p>
                        Session #{summary.session.id} recommendation: <strong>{summary.recommendation}</strong>
                    </p>
                    <p>Average Score: {summary.average_score.toFixed(2)}</p>
                    <p>Responses: {summary.response_count}</p>
                    {summary.strengths.length > 0 && (
                        <>
                            <h3>Strengths</h3>
                            <ul>
                                {summary.strengths.map((item) => (
                                    <li key={item}>{item}</li>
                                ))}
                            </ul>
                        </>
                    )}
                    {summary.risks.length > 0 && (
                        <>
                            <h3>Risks</h3>
                            <ul>
                                {summary.risks.map((item) => (
                                    <li key={item}>{item}</li>
                                ))}
                            </ul>
                        </>
                    )}
                </section>
            )}

            <section className="panel" aria-label="Kits and Sessions">
                <h2>Kits</h2>
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Role</th>
                            <th>Level</th>
                            <th>Questions</th>
                            <th>Created</th>
                        </tr>
                    </thead>
                    <tbody>
                        {kits.length === 0 ? (
                            <tr>
                                <td colSpan={5}>No kits yet.</td>
                            </tr>
                        ) : (
                            kits.map((kit) => (
                                <tr key={kit.id}>
                                    <td>{kit.id}</td>
                                    <td>{kit.role}</td>
                                    <td>{kit.level}</td>
                                    <td>{kit.questions.length}</td>
                                    <td>{new Date(kit.created_at).toLocaleString()}</td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>

                <h2>Sessions</h2>
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Candidate</th>
                            <th>Interviewer</th>
                            <th>Mode</th>
                            <th>Status</th>
                            <th>Recommendation</th>
                        </tr>
                    </thead>
                    <tbody>
                        {sessions.length === 0 ? (
                            <tr>
                                <td colSpan={6}>No sessions yet.</td>
                            </tr>
                        ) : (
                            sessions.map((session) => (
                                <tr key={session.id}>
                                    <td>{session.id}</td>
                                    <td>{session.candidate_name}</td>
                                    <td>{session.interviewer}</td>
                                    <td>{session.mode}</td>
                                    <td>
                                        <SessionBadge status={session.status} />
                                    </td>
                                    <td>{session.recommendation ?? "pending"}</td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </section>

            <footer className="status-strip">
                <span>{message}</span>
                {error && <strong className="error-text">{error}</strong>}
            </footer>
        </main>
    );
}
