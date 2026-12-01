import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type { JobResponse } from "../types/api";

interface JobPanelProps {
  selectedJob: JobResponse | null;
  savedJobs: JobResponse[];
  onJobReady: (job: JobResponse) => void;
}

export function JobPanel({ selectedJob, savedJobs, onJobReady }: JobPanelProps) {
  const [jobText, setJobText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const result = await apiClient.createJobFromText(jobText);
      onJobReady(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to extract job requirements.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card" aria-labelledby="job-heading">
      <div className="card-header">
        <div>
          <h2 id="job-heading">2. Target Job Description</h2>
          <p className="muted">Paste a job posting to extract required and preferred skills.</p>
        </div>
        {savedJobs.length > 0 && (
          <label className="inline-select">
            <span>Saved:</span>
            <select
              aria-label="Select saved job"
              value={selectedJob?.id ?? ""}
              onChange={(e) => {
                const found = savedJobs.find((j) => j.id === e.target.value);
                if (found) onJobReady(found);
              }}
            >
              <option value="" disabled>
                Choose job...
              </option>
              {savedJobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.requirements.title}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      <form onSubmit={handleSubmit} className="stack">
        <label className="field">
          <span>Job Description Text</span>
          <textarea
            rows={7}
            value={jobText}
            onChange={(e) => setJobText(e.target.value)}
            placeholder="Paste job description requirements, responsibilities, and skills..."
          />
        </label>

        {error && (
          <div className="alert error" role="alert">
            {error}
          </div>
        )}

        <button
          type="submit"
          className="btn primary"
          disabled={jobText.trim().length === 0 || loading}
        >
          {loading ? "Extracting Requirements..." : "Extract Job Requirements"}
        </button>
      </form>

      {selectedJob && (
        <div className="summary-box">
          <h3>Extracted Job Requirements</h3>
          <p className="summary-title">
            {selectedJob.requirements.title}
            {selectedJob.requirements.company && (
              <span className="muted"> @ {selectedJob.requirements.company}</span>
            )}
          </p>

          <div className="mini-list">
            <strong>Required Skills:</strong>
            <div className="pill-group">
              {selectedJob.requirements.required_skills.length > 0 ? (
                selectedJob.requirements.required_skills.map((skill) => (
                  <span key={skill} className="pill">
                    {skill}
                  </span>
                ))
              ) : (
                <span className="muted">None specified</span>
              )}
            </div>
          </div>

          {selectedJob.requirements.preferred_skills.length > 0 && (
            <div className="mini-list">
              <strong>Preferred Skills:</strong>
              <div className="pill-group">
                {selectedJob.requirements.preferred_skills.map((skill) => (
                  <span key={skill} className="pill subtle">
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
