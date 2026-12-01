export interface WorkExperience {
  role: string;
  company: string;
  start_year: number | null;
  end_year: number | null;
  is_current: boolean;
  description: string | null;
  highlights: string[];
  skills_used: string[];
}

export interface EducationItem {
  degree: string;
  institution: string;
  field_of_study: string | null;
  graduation_year: number | null;
}

export interface ProjectItem {
  name: string;
  description: string | null;
  technologies: string[];
  highlights: string[];
}

export interface CandidateProfile {
  full_name: string;
  headline: string | null;
  summary: string | null;
  location: string | null;
  years_of_experience: number | null;
  skills: string[];
  experience: WorkExperience[];
  education: EducationItem[];
  projects: ProjectItem[];
  languages: string[];
}

export interface CandidateResponse {
  id: string;
  created_at: string;
  source_filename: string | null;
  profile: CandidateProfile;
}

export interface ExperienceRequirement {
  min_years: number | null;
  max_years: number | null;
  level: string | null;
}

export interface EducationRequirement {
  minimum_degree: string | null;
  preferred_fields: string[];
  is_required: boolean;
}

export interface JobRequirements {
  title: string;
  company: string | null;
  location: string | null;
  summary: string | null;
  required_skills: string[];
  preferred_skills: string[];
  experience: ExperienceRequirement | null;
  education: EducationRequirement | null;
  responsibilities: string[];
  languages: string[];
}

export interface JobResponse {
  id: string;
  created_at: string;
  requirements: JobRequirements;
}

export interface MatchScoreBreakdown {
  required_score: number;
  preferred_score: number;
  required_weight: number;
  preferred_weight: number;
  overall_score: number;
  explanation: string;
}

export interface SkillMatchResult {
  matched_required_skills: string[];
  matched_preferred_skills: string[];
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  additional_candidate_skills: string[];
  normalized_candidate_skills: string[];
  normalized_required_skills: string[];
  normalized_preferred_skills: string[];
  score: MatchScoreBreakdown;
}

export interface SkillEvidence {
  skill: string;
  evidence_type: "explicit" | "inferred";
  source_section: string;
  source_label: string;
  excerpt: string;
}

export interface SkillRecommendation {
  target_skill: string;
  gap_type: "required" | "preferred";
  priority: "high" | "medium" | "low";
  reason: string;
  suggested_action: string;
  related_experience: string[];
}

export interface CareerRecommendationReport {
  job_title: string;
  match_score: number;
  matched_skills_evidence: SkillEvidence[];
  recommendations: SkillRecommendation[];
  summary: string;
}

export interface AnalysisResponse {
  id: string;
  candidate_id: string;
  job_id: string;
  created_at: string;
  match_result: SkillMatchResult;
  recommendations: CareerRecommendationReport;
}

export interface InterviewQuestion {
  question_id: string;
  question: string;
  category: "technical" | "practical" | "behavioral";
  target_skill: string | null;
  rationale: string;
}

export interface AnswerEvaluation {
  relevance: "high" | "moderate" | "low";
  technical_accuracy: "strong" | "partial" | "needs_improvement" | "not_applicable";
  clarity: "clear" | "adequate" | "unclear";
  depth: "deep" | "moderate" | "surface";
  evidence_observed: string[];
  subjective_feedback: string;
  improvement_suggestions: string[];
}

export interface InterviewTurn {
  question: InterviewQuestion;
  answer: string | null;
  evaluation: AnswerEvaluation | null;
}

export interface InterviewSession {
  session_id: string;
  candidate: CandidateProfile;
  job: JobRequirements;
  status: "initialized" | "in_progress" | "completed";
  max_questions: number;
  turns: InterviewTurn[];
}

export interface InterviewSessionResponse {
  id: string;
  candidate_id: string;
  job_id: string;
  created_at: string;
  updated_at: string;
  session: InterviewSession;
}

export interface HealthResponse {
  status: string;
  database_configured: boolean;
}
