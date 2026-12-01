import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type { CandidateResponse } from "../types/api";

interface CandidatePanelProps {
  selectedCandidate: CandidateResponse | null;
  savedCandidates: CandidateResponse[];
  onCandidateReady: (candidate: CandidateResponse) => void;
}

export function CandidatePanel({
  selectedCandidate,
  savedCandidates,
  onCandidateReady,
}: CandidatePanelProps) {
  const [mode, setMode] = useState<"upload" | "paste">("upload");
  const [file, setFile] = useState<File | null>(null);
  const [cvText, setCvText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const result =
        mode === "upload"
          ? await apiClient.uploadCandidateCv(file!)
          : await apiClient.createCandidateFromText(cvText);
      onCandidateReady(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to process CV.");
    } finally {
      setLoading(false);
    }
  }

  const canSubmit = mode === "upload" ? file !== null : cvText.trim().length > 0;

  return (
    <section className="card" aria-labelledby="candidate-heading">
      <div className="card-header">
        <div>
          <h2 id="candidate-heading">1. Candidate CV</h2>
          <p className="muted">Upload a PDF, DOCX, or TXT CV or paste CV text.</p>
        </div>
        {savedCandidates.length > 0 && (
          <label className="inline-select">
            <span>Saved:</span>
            <select
              aria-label="Select saved candidate"
              value={selectedCandidate?.id ?? ""}
              onChange={(e) => {
                const found = savedCandidates.find((c) => c.id === e.target.value);
                if (found) onCandidateReady(found);
              }}
            >
              <option value="" disabled>
                Choose profile...
              </option>
              {savedCandidates.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.profile.headline || c.profile.full_name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      <div className="segmented" role="tablist" aria-label="CV input method">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "upload"}
          className={mode === "upload" ? "active" : ""}
          onClick={() => setMode("upload")}
        >
          Upload File
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "paste"}
          className={mode === "paste" ? "active" : ""}
          onClick={() => setMode("paste")}
        >
          Paste Text
        </button>
      </div>

      <form onSubmit={handleSubmit} className="stack">
        {mode === "upload" ? (
          <label className="field">
            <span>CV Document (.pdf, .docx, .txt, max 5 MB)</span>
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
        ) : (
          <label className="field">
            <span>CV Text</span>
            <textarea
              rows={6}
              value={cvText}
              onChange={(e) => setCvText(e.target.value)}
              placeholder="Paste candidate CV text here..."
            />
          </label>
        )}

        {error && (
          <div className="alert error" role="alert">
            {error}
          </div>
        )}

        <button type="submit" className="btn primary" disabled={!canSubmit || loading}>
          {loading ? "Extracting Profile..." : "Extract Candidate Profile"}
        </button>
      </form>

      {selectedCandidate && (
        <div className="summary-box">
          <h3>Extracted Profile Summary</h3>
          <p className="summary-title">
            {selectedCandidate.profile.headline || "Candidate Profile"}
            {selectedCandidate.profile.years_of_experience !== null && (
              <span className="badge">
                {selectedCandidate.profile.years_of_experience} yrs exp
              </span>
            )}
          </p>
          {selectedCandidate.profile.summary && (
            <p className="muted">{selectedCandidate.profile.summary}</p>
          )}

          <div className="pill-group">
            {selectedCandidate.profile.skills.length > 0 ? (
              selectedCandidate.profile.skills.map((skill) => (
                <span key={skill} className="pill">
                  {skill}
                </span>
              ))
            ) : (
              <span className="muted">No explicit skills listed.</span>
            )}
          </div>

          {selectedCandidate.profile.experience.length > 0 && (
            <div className="mini-list">
              <strong>Experience:</strong>
              <ul>
                {selectedCandidate.profile.experience.map((exp, idx) => (
                  <li key={`${exp.role}-${idx}`}>
                    {exp.role} — {exp.company}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
