import { api } from "../services/api-client";
import { storage } from "../storage/index";
import type { Job, Application, CachedAnalysis, AuthState } from "../types/index";

const CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes
const NOTIFICATION_TTL_MS = 4000;

function notify(id: string, title: string, message: string) {
  chrome.notifications.create(id, {
    type: "basic",
    iconUrl: chrome.runtime.getURL("assets/icons/icon48.svg"),
    title,
    message,
    priority: 2,
  });
  setTimeout(() => chrome.notifications.clear(id), NOTIFICATION_TTL_MS);
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create("syncCache", { periodInMinutes: 5 });
  chrome.alarms.create("refreshSession", { periodInMinutes: 45 });
});

chrome.alarms.onAlarm.addListener(async (alarm) => {
  switch (alarm.name) {
    case "syncCache":
      await evictStaleCache();
      break;
    case "refreshSession":
      await tryRefreshSession();
      break;
  }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  const handler = messageHandlers[message.type as keyof typeof messageHandlers];
  if (handler) {
    handler(message.payload).then(sendResponse).catch((err) => {
      sendResponse({ error: err.message });
    });
    return true;
  }
});

const messageHandlers = {
  AUTH_LOGIN: async (payload: { email: string; password: string }) => {
    const tokens = await api.login(payload.email, payload.password);
    await storage.saveAuth(tokens);
    return { success: true, user: tokens.user };
  },

  AUTH_LOGOUT: async () => {
    await storage.clearAuth();
    return { success: true };
  },

  AUTH_CHECK: async () => {
    const token = await storage.getAccessToken();
    const user = await storage.getUser();
    return { isAuthenticated: !!token, user };
  },

  JOB_IMPORT: async (payload: {
    jobUrl: string;
    title: string;
    company: string;
    location: string | undefined;
    description: string;
  }) => {
    const job = await api.importJob({
      job_url: payload.jobUrl,
      role_title: payload.title,
      company_name: payload.company,
      location: payload.location,
      description_md: payload.description,
      source: "linkedin",
    });
    return { success: true, job };
  },

  JOB_SAVE: async (payload: { jobId: string }) => {
    await api.saveJob(payload.jobId);
    return { success: true };
  },

  JOB_UNSAVE: async (payload: { jobId: string }) => {
    await api.unsaveJob(payload.jobId);
    return { success: true };
  },

  JOB_REJECT: async (payload: { jobId: string }) => {
    await api.rejectJob(payload.jobId);
    return { success: true };
  },

  ATS_EVALUATE: async (payload: { jobId: string; resumeVersionId: string }) => {
    const evalResult = await api.evaluateAI(payload.jobId, payload.resumeVersionId);
    await cacheAnalysis(payload.jobId, {
      jobId: payload.jobId,
      timestamp: Date.now(),
      atsScore: evalResult.ats_score,
      matchScore: null,
      missingSkills: evalResult.missing_keywords,
      matchedSkills: evalResult.matched_keywords,
    });
    notify("ats_done", "ATS Analysis Complete", `Score: ${evalResult.ats_score}% | ${evalResult.missing_keywords.length} missing skills`);
    return evalResult;
  },

  RESUME_TAILOR: async (payload: { jobId: string }) => {
    const version = await api.tailorResume(payload.jobId);
    notify("tailor_done", "Resume Tailored", `Version ${version.version_number} created`);
    return version;
  },

  COVER_LETTER_GENERATE: async (payload: { jobId: string; resumeId: string }) => {
    const cl = await api.generateCoverLetter({ job_id: payload.jobId, master_resume_id: payload.resumeId });
    notify("cl_done", "Cover Letter Ready", "Click to view or copy");
    return cl;
  },

  APPLICATION_CREATE: async (payload: { jobId: string; status?: string }) => {
    const app = await api.createApplication({ job_id: payload.jobId, status: payload.status || "saved" });
    return app;
  },

  APPLICATION_UPDATE_STATUS: async (payload: { applicationId: string; status: string }) => {
    const app = await api.updateApplicationStatus(payload.applicationId, payload.status);
    notify("status_update", "Application Updated", `Status changed to ${payload.status}`);
    return app;
  },

  PIPELINE_GET: async () => {
    return api.getPipeline();
  },

  RESUMES_LIST: async () => {
    return api.getResumes();
  },

  COVER_LETTERS_BY_JOB: async (payload: { jobId: string }) => {
    return api.getCoverLettersByJob(payload.jobId);
  },

  GET_CACHED_ANALYSIS: async (payload: { jobId: string }) => {
    const cache = await storage.getAnalysisCache();
    const entry = cache[payload.jobId] as CachedAnalysis | undefined;
    if (entry && Date.now() - entry.timestamp < CACHE_TTL_MS) {
      return entry;
    }
    return null;
  },

  JOB_MATCH: async (payload: { jobId: string }) => {
    return api.runJobMatch(payload.jobId);
  },

  GET_JOB_MATCH: async (payload: { jobId: string }) => {
    return api.getJobMatch(payload.jobId);
  },
};

async function cacheAnalysis(jobId: string, data: CachedAnalysis): Promise<void> {
  const cache = await storage.getAnalysisCache();
  cache[jobId] = data;
  await storage.setAnalysisCache(cache);
}

async function evictStaleCache(): Promise<void> {
  const cache = await storage.getAnalysisCache();
  const now = Date.now();
  let changed = false;
  for (const [key, entry] of Object.entries(cache)) {
    const e = entry as CachedAnalysis;
    if (now - e.timestamp > CACHE_TTL_MS) {
      delete cache[key];
      changed = true;
    }
  }
  if (changed) {
    await storage.setAnalysisCache(cache);
  }
}

async function tryRefreshSession(): Promise<void> {
  const refreshToken = await storage.getRefreshToken();
  if (!refreshToken) return;
  try {
    const tokens = await api.refreshToken(refreshToken);
    await storage.saveAuth(tokens);
  } catch {
    await storage.clearAuth();
  }
}
