import type { AuthTokens, User, Job, ATSEvaluation, Application, PipelineGroup, CoverLetter, ResumeMaster, ResumeVersion } from "../types/index";

const STORAGE_KEYS = {
  ACCESS_TOKEN: "jsos_access_token",
  REFRESH_TOKEN: "jsos_refresh_token",
  USER: "jsos_user",
  SETTINGS: "jsos_settings",
  ANALYSIS_CACHE: "jsos_analysis_cache",
} as const;

export class StorageService {
  async getAccessToken(): Promise<string | null> {
    const result = await chrome.storage.local.get(STORAGE_KEYS.ACCESS_TOKEN);
    return result[STORAGE_KEYS.ACCESS_TOKEN] ?? null;
  }

  async setAccessToken(token: string): Promise<void> {
    await chrome.storage.local.set({ [STORAGE_KEYS.ACCESS_TOKEN]: token });
  }

  async getRefreshToken(): Promise<string | null> {
    const result = await chrome.storage.local.get(STORAGE_KEYS.REFRESH_TOKEN);
    return result[STORAGE_KEYS.REFRESH_TOKEN] ?? null;
  }

  async setRefreshToken(token: string): Promise<void> {
    await chrome.storage.local.set({ [STORAGE_KEYS.REFRESH_TOKEN]: token });
  }

  async getUser(): Promise<User | null> {
    const result = await chrome.storage.local.get(STORAGE_KEYS.USER);
    return result[STORAGE_KEYS.USER] ?? null;
  }

  async setUser(user: User): Promise<void> {
    await chrome.storage.local.set({ [STORAGE_KEYS.USER]: user });
  }

  async getSettings(): Promise<Record<string, unknown>> {
    const result = await chrome.storage.sync.get(STORAGE_KEYS.SETTINGS);
    return result[STORAGE_KEYS.SETTINGS] ?? {};
  }

  async setSettings(settings: Record<string, unknown>): Promise<void> {
    await chrome.storage.sync.set({ [STORAGE_KEYS.SETTINGS]: settings });
  }

  async getAnalysisCache(): Promise<Record<string, unknown>> {
    const result = await chrome.storage.local.get(STORAGE_KEYS.ANALYSIS_CACHE);
    return result[STORAGE_KEYS.ANALYSIS_CACHE] ?? {};
  }

  async setAnalysisCache(cache: Record<string, unknown>): Promise<void> {
    await chrome.storage.local.set({ [STORAGE_KEYS.ANALYSIS_CACHE]: cache });
  }

  async clearAuth(): Promise<void> {
    await chrome.storage.local.remove([STORAGE_KEYS.ACCESS_TOKEN, STORAGE_KEYS.REFRESH_TOKEN, STORAGE_KEYS.USER]);
  }

  async saveAuth(tokens: AuthTokens): Promise<void> {
    await Promise.all([
      this.setAccessToken(tokens.access_token),
      this.setRefreshToken(tokens.refresh_token),
      this.setUser(tokens.user),
    ]);
  }
}

export const storage = new StorageService();
