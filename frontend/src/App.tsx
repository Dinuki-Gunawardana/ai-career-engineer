import { useEffect, useState } from "react";
import { apiClient } from "./api/client";
import { AnalysisDashboard } from "./components/AnalysisDashboard";
import { CandidatePanel } from "./components/CandidatePanel";
import { InterviewPanel } from "./components/InterviewPanel";
import { JobPanel } from "./components/JobPanel";
import type {
  AnalysisResponse,
  CandidateResponse,
  HealthResponse,
  JobResponse,
} from "./types/api";

type ActiveTab = "inputs" | "analysis" | "interview";

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("inputs");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState(false);

  const [savedCandidates, setSavedCandidates] = useState<CandidateResponse[]>([]);
  const [savedJobs, setSavedJobs] = useState<JobResponse[]>([]);
  const [selectedCandidate, setSelectedCandidate] = useState<CandidateResponse | null>(null);
  const [selectedJob, setSelectedJob] = useState<JobResponse | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function bootstrap() {
      try {
        const status = await apiClient.checkHealth();
        if (cancelled) return;
        setHealth(status);
        setHealthError(false);

        if (status.database_configured) {
          const [candidates, jobs] = await Promise.all([
            apiClient.listCandidates(),
            apiClient.listJobs(),
          ]);
          if (cancelled) return;
          setSavedCandidates(candidates);
          setSavedJobs(jobs);
        }
      } catch {
        if (!cancelled) {
          setHealthError(true);
        }
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);

  function handleCandidateReady(candidate: CandidateResponse) {
    setSelectedCandidate(candidate);
    setAnalysis(null);
    setSavedCandidates((prev) => [candidate, ...prev.filter((c) => c.id !== candidate.id)]);
  }

  function handleJobReady(job: JobResponse) {
    setSelectedJob(job);
    setAnalysis(null);
    setSavedJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div>
            <h1>AI Career Engineer</h1>
            <p className="muted">
              CV analysis, skill matching, evidence-based recommendations, and interview practice
            </p>
          </div>
          <div className="status-pill-wrap">
            {healthError ? (
              <span className="badge danger">Backend Offline</span>
            ) : health ? (
              <span className={`badge ${health.database_configured ? "success" : "warn"}`}>
                API Online {health.database_configured ? "• DB Connected" : "• DB Unconfigured"}
              </span>
            ) : (
              <span className="badge">Connecting...</span>
            )}
          </div>
        </div>

        <nav className="tabs" aria-label="Workspace sections">
          <button
            type="button"
            className={activeTab === "inputs" ? "tab active" : "tab"}
            onClick={() => setActiveTab("inputs")}
          >
            1. CV &amp; Job Setup
          </button>
          <button
            type="button"
            className={activeTab === "analysis" ? "tab active" : "tab"}
            onClick={() => setActiveTab("analysis")}
          >
            2. Match &amp; Recommendations
          </button>
          <button
            type="button"
            className={activeTab === "interview" ? "tab active" : "tab"}
            onClick={() => setActiveTab("interview")}
          >
            3. Interview Practice
          </button>
        </nav>
      </header>

      <main className="container">
        {activeTab === "inputs" && (
          <div className="grid-2">
            <CandidatePanel
              selectedCandidate={selectedCandidate}
              savedCandidates={savedCandidates}
              onCandidateReady={handleCandidateReady}
            />
            <JobPanel
              selectedJob={selectedJob}
              savedJobs={savedJobs}
              onJobReady={handleJobReady}
            />
          </div>
        )}

        {activeTab === "analysis" && (
          <AnalysisDashboard
            candidate={selectedCandidate}
            job={selectedJob}
            analysis={analysis}
            onAnalysisReady={setAnalysis}
          />
        )}

        {activeTab === "interview" && (
          <InterviewPanel candidate={selectedCandidate} job={selectedJob} />
        )}
      </main>
    </div>
  );
}

export default App;
