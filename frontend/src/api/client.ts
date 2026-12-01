import type {
  AnalysisResponse,
  AnswerEvaluation,
  CandidateResponse,
  HealthResponse,
  InterviewQuestion,
  InterviewSessionResponse,
  JobResponse,
} from "../types/api";

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");

function buildUrl(path: string): string {
  if (import.meta.env.DEV) {
    // In Vite dev mode, /api is proxied to VITE_API_BASE_URL (default http://127.0.0.1:8000).
    return path;
  }
  return RAW_BASE_URL ? `${RAW_BASE_URL}${path}` : path;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(buildUrl(path), init);
  const text = await response.text();

  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = null;
    }
  }

  if (!response.ok) {
    const detail =
      parsed && typeof parsed === "object" && "detail" in parsed
        ? String((parsed as { detail: unknown }).detail)
        : `Request failed with HTTP ${response.status}`;
    throw new ApiError(response.status, detail);
  }

  return parsed as T;
}

export const apiClient = {
  checkHealth(): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/api/health");
  },

  uploadCandidateCv(file: File): Promise<CandidateResponse> {
    const formData = new FormData();
    formData.append("file", file);
    return requestJson<CandidateResponse>("/api/candidates/upload", {
      method: "POST",
      body: formData,
    });
  },

  createCandidateFromText(cvText: string, sourceFilename?: string): Promise<CandidateResponse> {
    return requestJson<CandidateResponse>("/api/candidates/text", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cv_text: cvText,
        source_filename: sourceFilename || null,
      }),
    });
  },

  listCandidates(): Promise<CandidateResponse[]> {
    return requestJson<CandidateResponse[]>("/api/candidates");
  },

  createJobFromText(jobText: string): Promise<JobResponse> {
    return requestJson<JobResponse>("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_text: jobText }),
    });
  },

  listJobs(): Promise<JobResponse[]> {
    return requestJson<JobResponse[]>("/api/jobs");
  },

  createAnalysis(
    candidateId: string,
    jobId: string,
    useLlmRecommendations = false,
  ): Promise<AnalysisResponse> {
    return requestJson<AnalysisResponse>("/api/analyses", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        candidate_id: candidateId,
        job_id: jobId,
        use_llm_recommendations: useLlmRecommendations,
      }),
    });
  },

  createInterview(
    candidateId: string,
    jobId: string,
    maxQuestions = 5,
  ): Promise<InterviewSessionResponse> {
    return requestJson<InterviewSessionResponse>("/api/interviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        candidate_id: candidateId,
        job_id: jobId,
        max_questions: maxQuestions,
      }),
    });
  },

  requestNextQuestion(sessionId: string): Promise<InterviewQuestion> {
    return requestJson<InterviewQuestion>(`/api/interviews/${sessionId}/next-question`, {
      method: "POST",
    });
  },

  submitInterviewAnswer(sessionId: string, answer: string): Promise<AnswerEvaluation> {
    return requestJson<AnswerEvaluation>(`/api/interviews/${sessionId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer }),
    });
  },

  finishInterview(sessionId: string): Promise<InterviewSessionResponse> {
    return requestJson<InterviewSessionResponse>(`/api/interviews/${sessionId}/finish`, {
      method: "POST",
    });
  },

  getInterview(sessionId: string): Promise<InterviewSessionResponse> {
    return requestJson<InterviewSessionResponse>(`/api/interviews/${sessionId}`);
  },
};
