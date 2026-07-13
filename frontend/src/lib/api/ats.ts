/**
 * src/lib/api/ats.ts
 *
 * API client functions and TypeScript types for the hiring-agent
 * enhanced ATS evaluation endpoints.
 */

import api from "@/lib/api";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface CategoryScore {
  score: number;
  max: number;
  evidence: string;
  percentage?: number;
}

export interface ScoreBreakdown {
  open_source: CategoryScore;
  self_projects: CategoryScore;
  production: CategoryScore;
  technical_skills: CategoryScore;
}

export interface BonusItem {
  reason: string;
  points: number;
}

export interface DeductionItem {
  reason: string;
  points: number;
}

export interface BonusPoints {
  items: BonusItem[];
  total: number;
}

export interface Deductions {
  items: DeductionItem[];
  total: number;
}

export type HireRecommendation = "strong_yes" | "yes" | "maybe" | "no";

export interface HiringAgentReport {
  /** The stored ATSEvaluation ID */
  evaluation_id?: string;
  job_id?: string;
  resume_version_id?: string;
  company_name?: string;
  role_title?: string;

  /** Category-based scores (hiring-agent rubric) */
  scores: ScoreBreakdown;
  bonus_points: BonusPoints;
  deductions: Deductions;
  total_score: number;

  /** Hire recommendation */
  hire_recommendation: HireRecommendation;

  /** Narrative */
  summary: string;
  top_strengths: string[];
  key_gaps: string[];

  /** Standard ATS compatibility metrics */
  ats_score: number;
  keyword_match_score: number;
  format_score: number;

  /** GitHub enrichment info */
  github_enriched?: boolean;
  github_username?: string;
  model_used?: string;
  created_at?: string;
}

export interface EnhancedEvaluationRequest {
  job_id: string;
  resume_version_id: string;
  github_username?: string;
  model_override?: string;
}

// ---------------------------------------------------------------------------
// API Functions
// ---------------------------------------------------------------------------

export async function runEnhancedEvaluation(
  req: EnhancedEvaluationRequest
): Promise<HiringAgentReport> {
  return api.post<HiringAgentReport>("/ats/evaluate-enhanced", req, {}, true);
}

/**
 * Retrieve a stored hiring-agent evaluation report by ATSEvaluation ID.
 */
export async function getHiringAgentReport(
  evaluationId: string
): Promise<HiringAgentReport> {
  return api.get<HiringAgentReport>(
    `/ats/evaluations/${evaluationId}/hiring-agent-report`,
    {},
    true
  );
}

export interface InstantEvaluationRequest {
  resume_version_id: string;
  job_description?: string;
  job_url?: string;
  github_username?: string;
}

/**
 * Run instant hiring-agent evaluation against a raw description or URL.
 */
export async function evaluateInstant(
  req: InstantEvaluationRequest
): Promise<HiringAgentReport & { job_id: string }> {
  return api.post<HiringAgentReport & { job_id: string }>("/ats/evaluate-instant", req, {}, true);
}

/**
 * Finalize a draft job with company name and role title.
 */
export async function finalizeDraftJob(
  jobId: string,
  companyName: string,
  roleTitle: string
): Promise<any> {
  return api.post<any>(`/jobs/${jobId}/finalize-draft`, {
    company_name: companyName,
    role_title: roleTitle,
  }, {}, true);
}


// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

export const HIRE_RECOMMENDATION_CONFIG: Record<
  HireRecommendation,
  { label: string; color: string; emoji: string }
> = {
  strong_yes: { label: "Strong Hire", color: "#10b981", emoji: "🚀" },
  yes: { label: "Hire", color: "#3b82f6", emoji: "✅" },
  maybe: { label: "Maybe", color: "#f59e0b", emoji: "🤔" },
  no: { label: "No Hire", color: "#ef4444", emoji: "❌" },
};

export function getTotalCategoryScore(scores: ScoreBreakdown): number {
  return (
    scores.open_source.score +
    scores.self_projects.score +
    scores.production.score +
    scores.technical_skills.score
  );
}

export function getScoreColor(score: number, max: number): string {
  const pct = (score / max) * 100;
  if (pct >= 80) return "#10b981"; // green
  if (pct >= 60) return "#3b82f6"; // blue
  if (pct >= 40) return "#f59e0b"; // amber
  return "#ef4444"; // red
}
