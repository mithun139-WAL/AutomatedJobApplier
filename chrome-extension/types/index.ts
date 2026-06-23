export interface User {
  id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  is_active: boolean;
  is_verified: boolean;
  is_superuser: boolean;
  last_login_at: string | null;
  locale: string;
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Job {
  id: string;
  user_id: string;
  source: string;
  source_url: string;
  company_name: string;
  role_title: string;
  location: string | null;
  work_mode: string | null;
  employment_type: string | null;
  salary_min: number | null;
  salary_max: number | null;
  description_md: string | null;
  tech_stack: string[];
  status: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ResumeMaster {
  id: string;
  user_id: string;
  name: string;
  is_default: boolean;
  parsing_status: string;
  content_markdown: string | null;
  created_at: string;
  updated_at: string;
  files: ResumeFile[];
}

export interface ResumeFile {
  id: string;
  s3_key: string;
  mime_type: string;
}

export interface ResumeVersion {
  id: string;
  master_resume_id: string;
  job_id: string | null;
  version_number: number;
  status: string;
  content_markdown: string | null;
  is_approved: boolean;
  ats_score: number | null;
  created_at: string;
}

export interface ATSEvaluation {
  id: string;
  user_id: string;
  job_id: string;
  resume_version_id: string;
  iteration_number: number;
  ats_score: number;
  keyword_match_score: number;
  format_score: number;
  relevance_score: number;
  matched_keywords: string[];
  missing_keywords: string[];
  strengths: Record<string, unknown>;
  weaknesses: Record<string, unknown>;
  recommendations: Record<string, unknown>;
  model_used: string;
  passed_threshold: boolean;
  created_at: string;
}

export interface Application {
  id: string;
  user_id: string;
  job_id: string;
  resume_version_id: string | null;
  status: ApplicationStatus;
  cover_letter: string | null;
  cover_letter_s3_key: string | null;
  applied_at: string | null;
  applied_via: string | null;
  ats_score_at_apply: number | null;
  follow_up_date: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export enum ApplicationStatus {
  SAVED = "saved",
  READY = "ready",
  APPLIED = "applied",
  SCREENING = "screening",
  ONLINE_ASSESSMENT = "online_assessment",
  TECHNICAL_ROUND = "technical_round",
  MANAGER_ROUND = "manager_round",
  HR_ROUND = "hr_round",
  OFFER = "offer",
  REJECTED = "rejected",
  WITHDRAWN = "withdrawn",
  ACCEPTED = "accepted",
}

export interface CoverLetter {
  id: string;
  user_id: string;
  job_id: string;
  title: string;
  content: string;
  version_number: number;
  is_active: boolean;
  s3_key: string | null;
  created_at: string;
  updated_at: string;
}

export interface PipelineGroup {
  status: ApplicationStatus;
  applications: Application[];
}

export interface LinkedInJobData {
  jobId: string;
  title: string;
  company: string;
  location: string;
  description: string;
  applyUrl: string;
  employmentType: string | null;
  experienceLevel: string | null;
  postedDate: string | null;
}

export interface JobAnalysisResult {
  job: Job;
  matchScore: number | null;
  atsScore: number | null;
  missingSkills: string[];
  matchedSkills: string[];
  existingApplication: Application | null;
  existingCoverLetter: CoverLetter | null;
}

export interface ExtensionSettings {
  defaultResumeId: string | null;
  autoAnalyze: boolean;
  autoSave: boolean;
  notificationsEnabled: boolean;
  theme: "dark" | "light";
  apiBaseUrl: string;
}

export const DEFAULT_SETTINGS: ExtensionSettings = {
  defaultResumeId: null,
  autoAnalyze: true,
  autoSave: false,
  notificationsEnabled: true,
  theme: "dark",
  apiBaseUrl: "http://localhost:8000/api/v1",
};

export interface CachedAnalysis {
  jobId: string;
  timestamp: number;
  atsScore: number | null;
  matchScore: number | null;
  missingSkills: string[];
  matchedSkills: string[];
}

export interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
}
