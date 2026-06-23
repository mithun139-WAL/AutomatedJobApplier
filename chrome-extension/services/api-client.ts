import { storage } from "../storage/index";
import type { AuthTokens, Job, ATSEvaluation, Application, PipelineGroup, CoverLetter, ResumeMaster, ResumeVersion } from "../types/index";

const MAX_RETRIES = 3;
const RETRY_DELAY_MS = 1000;
const REQUEST_TIMEOUT_MS = 30000;

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: string,
    public details?: unknown
  ) {
    super(message);
    this.name = "ApiError";
  }
}

class ApiClient {
  private baseUrl = "http://localhost:8000/api/v1";

  setBaseUrl(url: string) {
    this.baseUrl = url.replace(/\/+$/, "");
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown,
    isRetry = false
  ): Promise<T> {
    const token = await storage.getAccessToken();
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    try {
      const response = await fetch(`${this.baseUrl}${path}`, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });

      if (response.status === 401 && !isRetry) {
        const refreshed = await this.refreshAuth();
        if (refreshed) {
          return this.request<T>(method, path, body, true);
        }
        throw new ApiError("Session expired. Please log in again.", 401, "SESSION_EXPIRED");
      }

      if (!response.ok) {
        const errorBody = await response.json().catch(() => ({}));
        throw new ApiError(
          errorBody.detail || `Request failed with status ${response.status}`,
          response.status,
          errorBody.code,
          errorBody
        );
      }

      if (response.status === 204) {
        return undefined as T;
      }

      return response.json() as Promise<T>;
    } catch (error) {
      if (error instanceof ApiError) throw error;
      if (error instanceof DOMException && error.name === "AbortError") {
        throw new ApiError("Request timed out", 408, "TIMEOUT");
      }
      throw new ApiError(
        error instanceof Error ? error.message : "Network error",
        0,
        "NETWORK_ERROR"
      );
    } finally {
      clearTimeout(timeout);
    }
  }

  private async refreshAuth(): Promise<boolean> {
    try {
      const refreshToken = await storage.getRefreshToken();
      if (!refreshToken) return false;

      const response = await fetch(`${this.baseUrl}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (!response.ok) {
        await storage.clearAuth();
        return false;
      }

      const tokens: AuthTokens = await response.json();
      await storage.saveAuth(tokens);
      return true;
    } catch {
      await storage.clearAuth();
      return false;
    }
  }

  async retryWithBackoff<T>(
    fn: () => Promise<T>,
    maxRetries = MAX_RETRIES,
  ): Promise<T> {
    let lastError: Error | null = null;
    for (let attempt = 0; attempt < maxRetries; attempt++) {
      try {
        return await fn();
      } catch (err) {
        lastError = err instanceof Error ? err : new Error(String(err));
        if (attempt < maxRetries - 1) {
          await new Promise((r) => setTimeout(r, RETRY_DELAY_MS * Math.pow(2, attempt)));
        }
      }
    }
    throw lastError || new Error("Retry failed");
  }

  // Auth
  async login(email: string, password: string): Promise<AuthTokens> {
    return this.request<AuthTokens>("POST", "/auth/login", { email, password });
  }

  async refreshToken(refreshToken: string): Promise<AuthTokens> {
    return this.request<AuthTokens>("POST", "/auth/refresh", { refresh_token: refreshToken });
  }

  async getMe(): Promise<AuthTokens["user"]> {
    return this.request<AuthTokens["user"]>("GET", "/auth/me");
  }

  // Jobs
  async importJob(data: { job_url?: string; role_title?: string; company_name?: string; description_md?: string; location?: string; source?: string }): Promise<Job> {
    return this.retryWithBackoff(() =>
      this.request<Job>("POST", "/jobs/import", { ...data, source: data.source || "linkedin" })
    );
  }

  async getJob(jobId: string): Promise<Job> {
    return this.request<Job>("GET", `/jobs/${jobId}`);
  }

  async saveJob(jobId: string): Promise<void> {
    return this.request<void>("POST", `/jobs/${jobId}/save`);
  }

  async unsaveJob(jobId: string): Promise<void> {
    return this.request<void>("DELETE", `/jobs/${jobId}/save`);
  }

  async rejectJob(jobId: string): Promise<void> {
    return this.request<void>("POST", `/jobs/${jobId}/reject`);
  }

  async getSavedJobs(): Promise<Job[]> {
    return this.request<Job[]>("GET", "/jobs/saved");
  }

  // ATS
  async evaluateAI(jobId: string, resumeVersionId: string): Promise<ATSEvaluation> {
    return this.retryWithBackoff(() =>
      this.request<ATSEvaluation>("POST", `/ats/evaluate-ai?job_id=${jobId}&resume_version_id=${resumeVersionId}`)
    );
  }

  async getEvaluationDetail(evaluationId: string): Promise<ATSEvaluation> {
    return this.request<ATSEvaluation>("GET", `/ats/evaluations/${evaluationId}/detail`);
  }

  async getBestScore(resumeVersionId: string): Promise<{ ats_score: number } | null> {
    return this.request<{ ats_score: number }>("GET", `/ats/evaluations/${resumeVersionId}/history`).catch(() => null);
  }

  // Applications
  async createApplication(data: { job_id: string; resume_version_id?: string; status?: string }): Promise<Application> {
    return this.request<Application>("POST", "/applications", data);
  }

  async getApplications(): Promise<Application[]> {
    return this.request<Application[]>("GET", "/applications");
  }

  async getApplication(id: string): Promise<Application> {
    return this.request<Application>("GET", `/applications/${id}`);
  }

  async updateApplicationStatus(id: string, status: string, reason?: string): Promise<Application> {
    return this.request<Application>("PUT", `/applications/${id}/status`, { status, reason });
  }

  async getPipeline(): Promise<PipelineGroup[]> {
    return this.request<PipelineGroup[]>("GET", "/applications/pipeline");
  }

  // Resumes
  async getResumes(): Promise<ResumeMaster[]> {
    return this.request<ResumeMaster[]>("GET", "/resumes");
  }

  async getResumeVersions(resumeId: string): Promise<ResumeVersion[]> {
    return this.request<ResumeVersion[]>("GET", `/resumes/${resumeId}/versions`);
  }

  async tailorResume(jobId: string): Promise<ResumeVersion> {
    return this.retryWithBackoff(() =>
      this.request<ResumeVersion>("POST", `/jobs/${jobId}/tailor`)
    );
  }

  // Cover Letters
  async generateCoverLetter(data: { job_id: string; master_resume_id: string; title?: string }): Promise<CoverLetter> {
    return this.retryWithBackoff(() =>
      this.request<CoverLetter>("POST", "/cover-letters/generate", data)
    );
  }

  async getCoverLettersByJob(jobId: string): Promise<CoverLetter[]> {
    return this.request<CoverLetter[]>("GET", `/cover-letters/by-job/${jobId}`);
  }

  // Match
  async getJobMatch(jobId: string): Promise<{ match_score: number; missing_skills: string[]; matched_skills: string[] }> {
    return this.request("GET", `/jobs/${jobId}/match`);
  }

  async runJobMatch(jobId: string, resumeVersionId?: string): Promise<unknown> {
    return this.request("POST", `/jobs/${jobId}/match`, resumeVersionId ? { resume_version_id: resumeVersionId } : undefined);
  }
}

export const api = new ApiClient();
