import { useState } from "react";
import { apiClient, ApiError } from "../api/client";
import type { AnalysisResponse, CandidateResponse, JobResponse } from "../types/api";

interface AnalysisDashboardProps {
  candidate: CandidateResponse | null;
  job: JobResponse | null;
  analysis: AnalysisResponse | null;
  onAnalysisReady: (analysis: AnalysisResponse) => void;
}

export function AnalysisDashboard({
  candidate,
  job,
  analysis,
  onAnalysisReady,
}: AnalysisDashboardProps) {
  const [useLlm, setUseLlm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleRunAnalysis() {
    if (!candidate || !job) return;
    setError(null);
    setLoading(true);
    try {
      const result = await apiClient.createAnalysis(candidate.id, job.id, useLlm);
      onAnalysisReady(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to run analysis.");
    } finally {
      setLoading(false);
    }
  }

  if (!candidate || !job) {
    return (
      <section className="card empty-state">
        <h2>Match &amp; Recommendations Dashboard</h2>
        <p className="muted">
          Extract or select both a Candidate CV and a Target Job first to run skill matching and
          evidence-based recommendations.
        </p>
      </section>
    );
  }

  return (
    <div className="stack-lg">
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Skill Match &amp; Gap Analysis</h2>
            <p className="muted">
              Comparing <strong>{candidate.profile.headline || "Candidate"}</strong> against{" "}
              <strong>{job.requirements.title}</strong>
            </p>
          </div>
          <div className="actions-row">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={useLlm}
                onChange={(e) => setUseLlm(e.target.checked)}
              />
              <span>Enhance recommendations with Gemini</span>
            </label>
            <button
              type="button"
              className="btn primary"
              onClick={handleRunAnalysis}
              disabled={loading}
            >
              {loading ? "Analyzing..." : "Run Analysis"}
            </button>
          </div>
        </div>

        {error && (
          <div className="alert error" role="alert">
            {error}
          </div>
        )}
      </section>

      {analysis && (
        <>
          <section className="score-grid" aria-label="Match scores">
            <div className="score-card highlight">
              <span className="score-label">Overall Match</span>
              <strong className="score-value">{analysis.match_result.score.overall_score}%</strong>
            </div>
            <div className="score-card">
              <span className="score-label">Required Skills</span>
              <strong className="score-value">
                {analysis.match_result.score.required_score}%
              </strong>
            </div>
            <div className="score-card">
              <span className="score-label">Preferred Skills</span>
              <strong className="score-value">
                {analysis.match_result.score.preferred_score}%
              </strong>
            </div>
          </section>

          <p className="card muted">{analysis.match_result.score.explanation}</p>

          <section className="grid-2">
            <div className="card">
              <h3>Matched Skills</h3>
              <div className="pill-group">
                {analysis.match_result.matched_skills.length > 0 ? (
                  analysis.match_result.matched_skills.map((s) => (
                    <span key={s} className="pill success">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">No matched skills found.</span>
                )}
              </div>

              <h3 className="mt">Additional Candidate Skills</h3>
              <div className="pill-group">
                {analysis.match_result.additional_candidate_skills.length > 0 ? (
                  analysis.match_result.additional_candidate_skills.map((s) => (
                    <span key={s} className="pill subtle">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">None</span>
                )}
              </div>
            </div>

            <div className="card">
              <h3>Missing Required Skills</h3>
              <div className="pill-group">
                {analysis.match_result.missing_required_skills.length > 0 ? (
                  analysis.match_result.missing_required_skills.map((s) => (
                    <span key={s} className="pill danger">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">All required skills matched.</span>
                )}
              </div>

              <h3 className="mt">Missing Preferred Skills</h3>
              <div className="pill-group">
                {analysis.match_result.missing_preferred_skills.length > 0 ? (
                  analysis.match_result.missing_preferred_skills.map((s) => (
                    <span key={s} className="pill warn">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="muted">All preferred skills matched.</span>
                )}
              </div>
            </div>
          </section>

          <section className="card">
            <h3>Skill Evidence</h3>
            {analysis.recommendations.matched_skills_evidence.length === 0 ? (
              <p className="muted">No supporting evidence items recorded.</p>
            ) : (
              <ul className="evidence-list">
                {analysis.recommendations.matched_skills_evidence.map((ev, idx) => (
                  <li key={`${ev.skill}-${idx}`} className="evidence-item">
                    <div className="evidence-meta">
                      <strong>{ev.skill}</strong>
                      <span
                        className={`badge ${ev.evidence_type === "explicit" ? "success" : "warn"}`}
                      >
                        {ev.evidence_type}
                      </span>
                      <span className="muted">{ev.source_label}</span>
                    </div>
                    <p>{ev.excerpt}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card">
            <h3>Career Recommendations</h3>
            <p className="muted">{analysis.recommendations.summary}</p>
            {analysis.recommendations.recommendations.length === 0 ? (
              <p className="muted mt">No skill gaps require action.</p>
            ) : (
              <div className="stack mt">
                {analysis.recommendations.recommendations.map((rec) => (
                  <article key={rec.target_skill} className="rec-card">
                    <div className="evidence-meta">
                      <strong>{rec.target_skill}</strong>
                      <span
                        className={`badge ${rec.priority === "high" ? "danger" : "warn"}`}
                      >
                        {rec.priority} priority ({rec.gap_type})
                      </span>
                    </div>
                    <p>
                      <strong>Reason:</strong> {rec.reason}
                    </p>
                    <p>
                      <strong>Action:</strong> {rec.suggested_action}
                    </p>
                    {rec.related_experience.length > 0 && (
                      <p className="muted">
                        <strong>Connects to:</strong> {rec.related_experience.join(" | ")}
                      </p>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
