import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type {
  CandidateResponse,
  InterviewSessionResponse,
  JobResponse,
} from "../types/api";

interface InterviewPanelProps {
  candidate: CandidateResponse | null;
  job: JobResponse | null;
}

export function InterviewPanel({ candidate, job }: InterviewPanelProps) {
  const [sessionState, setSessionState] = useState<InterviewSessionResponse | null>(null);
  const [maxQuestions, setMaxQuestions] = useState(5);
  const [answerText, setAnswerText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!candidate || !job) {
    return (
      <section className="card empty-state">
        <h2>Interview Practice</h2>
        <p className="muted">
          Extract or select both a Candidate CV and a Target Job first to start a tailored
          interview session.
        </p>
      </section>
    );
  }

  const turns = sessionState?.session.turns ?? [];
  const pendingTurn = turns.length > 0 && turns[turns.length - 1].answer === null
    ? turns[turns.length - 1]
    : null;
  const isCompleted = sessionState?.session.status === "completed";

  async function handleStartSession() {
    if (!candidate || !job) return;
    setError(null);
    setLoading(true);
    try {
      const created = await apiClient.createInterview(candidate.id, job.id, maxQuestions);
      setSessionState(created);
      setAnswerText("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start interview session.");
    } finally {
      setLoading(false);
    }
  }

  async function handleNextQuestion() {
    if (!sessionState) return;
    setError(null);
    setLoading(true);
    try {
      await apiClient.requestNextQuestion(sessionState.id);
      const refreshed = await apiClient.getInterview(sessionState.id);
      setSessionState(refreshed);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate question.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmitAnswer(event: FormEvent) {
    event.preventDefault();
    if (!sessionState || !answerText.trim()) return;
    setError(null);
    setLoading(true);
    try {
      await apiClient.submitInterviewAnswer(sessionState.id, answerText);
      const refreshed = await apiClient.getInterview(sessionState.id);
      setSessionState(refreshed);
      setAnswerText("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit answer.");
    } finally {
      setLoading(false);
    }
  }

  async function handleFinish() {
    if (!sessionState) return;
    setError(null);
    setLoading(true);
    try {
      const finished = await apiClient.finishInterview(sessionState.id);
      setSessionState(finished);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to finish session.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="stack-lg">
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Tool-Using Interview Practice</h2>
            <p className="muted">
              Role: <strong>{job.requirements.title}</strong>
            </p>
          </div>
          <div className="actions-row">
            <label className="inline-select">
              <span>Questions:</span>
              <input
                type="number"
                min={1}
                max={20}
                value={maxQuestions}
                disabled={loading}
                onChange={(e) => setMaxQuestions(Number(e.target.value) || 5)}
              />
            </label>
            <button
              type="button"
              className="btn primary"
              onClick={handleStartSession}
              disabled={loading}
            >
              {sessionState ? "New Interview Session" : "Start Interview"}
            </button>
          </div>
        </div>

        {error && (
          <div className="alert error" role="alert">
            {error}
          </div>
        )}

        {sessionState && (
          <div className="actions-row mt">
            <span className="badge">Status: {sessionState.session.status}</span>
            <span className="muted">
              Turns: {turns.length} / {sessionState.session.max_questions}
            </span>
            {!isCompleted && !pendingTurn && (
              <button
                type="button"
                className="btn primary"
                onClick={handleNextQuestion}
                disabled={loading}
              >
                {loading ? "Generating Question..." : "Next Question"}
              </button>
            )}
            {!isCompleted && (
              <button
                type="button"
                className="btn secondary"
                onClick={handleFinish}
                disabled={loading}
              >
                Finish Interview
              </button>
            )}
          </div>
        )}
      </section>

      {pendingTurn && (
        <section className="card">
          <div className="evidence-meta">
            <span className="badge">{pendingTurn.question.category}</span>
            {pendingTurn.question.target_skill && (
              <span className="pill">{pendingTurn.question.target_skill}</span>
            )}
          </div>
          <h3 className="mt">{pendingTurn.question.question}</h3>
          <p className="muted">{pendingTurn.question.rationale}</p>

          <form onSubmit={handleSubmitAnswer} className="stack mt">
            <label className="field">
              <span>Your Answer</span>
              <textarea
                rows={5}
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                placeholder="Write a clear, concrete answer..."
              />
            </label>
            <button
              type="submit"
              className="btn primary"
              disabled={!answerText.trim() || loading}
            >
              {loading ? "Evaluating..." : "Submit Answer"}
            </button>
          </form>
        </section>
      )}

      {turns.some((t) => t.evaluation !== null) && (
        <section className="card">
          <h3>Completed Turns &amp; Evaluations</h3>
          <div className="stack mt">
            {turns
              .filter((t) => t.evaluation !== null)
              .map((turn) => (
                <article key={turn.question.question_id} className="rec-card">
                  <div className="evidence-meta">
                    <span className="badge">{turn.question.category}</span>
                    {turn.question.target_skill && (
                      <span className="pill">{turn.question.target_skill}</span>
                    )}
                  </div>
                  <p className="mt">
                    <strong>Q:</strong> {turn.question.question}
                  </p>
                  <p>
                    <strong>Your Answer:</strong> {turn.answer}
                  </p>
                  {turn.evaluation && (
                    <div className="eval-box">
                      <div className="pill-group">
                        <span className="badge">Relevance: {turn.evaluation.relevance}</span>
                        <span className="badge">
                          Accuracy: {turn.evaluation.technical_accuracy}
                        </span>
                        <span className="badge">Clarity: {turn.evaluation.clarity}</span>
                        <span className="badge">Depth: {turn.evaluation.depth}</span>
                      </div>
                      {turn.evaluation.evidence_observed.length > 0 && (
                        <div className="mini-list">
                          <strong>Evidence Observed:</strong>
                          <ul>
                            {turn.evaluation.evidence_observed.map((item, i) => (
                              <li key={i}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <p>
                        <strong>Qualitative Feedback:</strong>{" "}
                        {turn.evaluation.subjective_feedback}
                      </p>
                      {turn.evaluation.improvement_suggestions.length > 0 && (
                        <div className="mini-list">
                          <strong>Suggestions:</strong>
                          <ul>
                            {turn.evaluation.improvement_suggestions.map((sug, i) => (
                              <li key={i}>{sug}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}
                </article>
              ))}
          </div>
        </section>
      )}
    </div>
  );
}
