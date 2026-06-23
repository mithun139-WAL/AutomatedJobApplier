import { LinkedInAdapter } from "./adapter";
import type { LinkedInJobData } from "../../adapters/base";

let currentJob: LinkedInJobData | null = null;
let sidebarRoot: HTMLDivElement | null = null;
let adapter: LinkedInAdapter;

function init() {
  adapter = new LinkedInAdapter();

  if (adapter.detect()) {
    currentJob = adapter.extract();
    injectSidebar();
  }

  const cleanup = adapter.observe((job) => {
    currentJob = job;
    if (job) {
      if (!sidebarRoot) injectSidebar();
      updateSidebar(job);
    } else {
      if (sidebarRoot) sidebarRoot.style.display = "none";
    }
  });

  window.addEventListener("beforeunload", cleanup);
}

function injectSidebar() {
  if (sidebarRoot) return;

  sidebarRoot = document.createElement("div");
  sidebarRoot.id = "jsos-sidebar-root";
  sidebarRoot.innerHTML = `
    <div id="jsos-sidebar">
      <div id="jsos-header">
        <span id="jsos-logo">JSOS</span>
        <span id="jsos-title">Job Search OS</span>
        <button id="jsos-close">×</button>
      </div>
      <div id="jsos-content">
        <div id="jsos-loading">
          <div class="jsos-spinner"></div>
          <span>Detecting job...</span>
        </div>
      </div>
      <div id="jsos-footer">
        <span id="jsos-auth-status">Checking auth...</span>
      </div>
    </div>
  `;

  const style = document.createElement("style");
  style.textContent = getSidebarStyles();
  document.head.appendChild(style);

  document.body.appendChild(sidebarRoot);

  document.getElementById("jsos-close")?.addEventListener("click", () => {
    if (sidebarRoot) sidebarRoot.style.display = "none";
  });
}

function updateSidebar(job: LinkedInJobData) {
  const content = document.getElementById("jsos-content");
  if (!content) return;

  content.innerHTML = `
    <div class="jsos-job-info">
      <div class="jsos-label">JOB</div>
      <div class="jsos-value jsos-title">${escapeHtml(job.title)}</div>
      <div class="jsos-value jsos-company">${escapeHtml(job.company)}</div>
      ${job.location ? `<div class="jsos-value jsos-location">${escapeHtml(job.location)}</div>` : ""}
    </div>

    <div class="jsos-divider"></div>

    <div id="jsos-actions">
      <button class="jsos-btn jsos-btn-primary" id="jsos-save-btn" disabled>
        <span class="jsos-btn-icon">+</span> Save Job
      </button>
      <button class="jsos-btn jsos-btn-secondary" id="jsos-analyze-btn" disabled>
        Analyze
      </button>
      <button class="jsos-btn jsos-btn-secondary" id="jsos-tailor-btn" disabled>
        Tailor Resume
      </button>
      <button class="jsos-btn jsos-btn-secondary" id="jsos-cover-letter-btn" disabled>
        Cover Letter
      </button>
    </div>

    <div class="jsos-divider"></div>

    <div id="jsos-scores">
      <div class="jsos-score-row">
        <span>Match Score</span>
        <span class="jsos-score-value" id="jsos-match-score">—</span>
      </div>
      <div class="jsos-score-row">
        <span>ATS Score</span>
        <span class="jsos-score-value" id="jsos-ats-score">—</span>
      </div>
      <div class="jsos-score-row">
        <span>Missing Skills</span>
        <span class="jsos-score-value" id="jsos-missing-skills">—</span>
      </div>
    </div>

    <div class="jsos-divider"></div>

    <div id="jsos-application-status">
      <div class="jsos-label">APPLICATION STATUS</div>
      <div id="jsos-status-value" class="jsos-value">Not in pipeline</div>
    </div>

    <div class="jsos-divider"></div>

    <div id="jsos-cover-letter-preview" style="display:none">
      <div class="jsos-label">COVER LETTER</div>
      <div id="jsos-cover-letter-content" class="jsos-value jsos-clipped"></div>
    </div>
  `;

  attachActionHandlers(job);
  checkAuthAndEnable(job);
  loadExistingData(job);
}

function attachActionHandlers(job: LinkedInJobData) {
  document.getElementById("jsos-save-btn")?.addEventListener("click", async () => {
    const btn = document.getElementById("jsos-save-btn");
    if (btn) {
      btn.textContent = "Saving...";
      btn.classList.add("jsos-loading");
    }
    const resp = await sendMessage("JOB_IMPORT", {
      jobUrl: job.applyUrl,
      title: job.title,
      company: job.company,
      location: job.location,
      description: job.description,
    });
    if (resp?.success) {
      await sendMessage("JOB_SAVE", { jobId: resp.job.id });
      await sendMessage("APPLICATION_CREATE", { jobId: resp.job.id, status: "saved" });
      if (btn) {
        btn.textContent = "✓ Saved";
        btn.classList.remove("jsos-loading");
        btn.classList.add("jsos-success");
      }
    } else {
      if (btn) {
        btn.textContent = "✗ Failed";
        btn.classList.remove("jsos-loading");
        btn.classList.add("jsos-error");
        setTimeout(() => {
          btn.textContent = "Save Job";
          btn.classList.remove("jsos-error");
        }, 3000);
      }
    }
  });

  document.getElementById("jsos-analyze-btn")?.addEventListener("click", async () => {
    const resp = await sendMessage("JOB_IMPORT", {
      jobUrl: job.applyUrl,
      title: job.title,
      company: job.company,
      location: job.location,
      description: job.description,
    });
    if (resp?.success) {
      await runAnalysis(resp.job.id);
    }
  });

  document.getElementById("jsos-tailor-btn")?.addEventListener("click", async () => {
    const resp = await sendMessage("JOB_IMPORT", {
      jobUrl: job.applyUrl,
      title: job.title,
      company: job.company,
      location: job.location,
      description: job.description,
    });
    if (resp?.success) {
      const res = await sendMessage("RESUME_TAILOR", { jobId: resp.job.id });
      if (res && !res.error) {
        const btn = document.getElementById("jsos-tailor-btn");
        if (btn) {
          btn.textContent = "✓ Tailored";
          btn.classList.add("jsos-success");
        }
      }
    }
  });

  document.getElementById("jsos-cover-letter-btn")?.addEventListener("click", async () => {
    const resumes = await sendMessage("RESUMES_LIST");
    const defaultResume = Array.isArray(resumes) ? resumes.find((r: any) => r.is_default) || resumes[0] : null;
    if (!defaultResume) return;

    const resp = await sendMessage("JOB_IMPORT", {
      jobUrl: job.applyUrl,
      title: job.title,
      company: job.company,
      location: job.location,
      description: job.description,
    });
    if (resp?.success) {
      const cl = await sendMessage("COVER_LETTER_GENERATE", {
        jobId: resp.job.id,
        resumeId: defaultResume.id,
      });
      if (cl && cl.content) {
        const preview = document.getElementById("jsos-cover-letter-preview");
        const content = document.getElementById("jsos-cover-letter-content");
        if (preview) preview.style.display = "block";
        if (content) content.textContent = cl.content.substring(0, 500) + "...";
      }
    }
  });
}

async function loadExistingData(job: LinkedInJobData) {
  const cached = await sendMessage("GET_CACHED_ANALYSIS", { jobId: job.jobId });
  if (cached) {
    setScore("jsos-match-score", cached.matchScore);
    setScore("jsos-ats-score", cached.atsScore);
    const msEl = document.getElementById("jsos-missing-skills");
    if (msEl) msEl.textContent = String(cached.missingSkills?.length || "—");
  }
}

async function runAnalysis(jobId: string) {
  const btn = document.getElementById("jsos-analyze-btn");
  if (btn) {
    btn.textContent = "Analyzing...";
    btn.classList.add("jsos-loading");
  }

  try {
    const matchResult = await sendMessage("JOB_MATCH", { jobId });
    if (matchResult && !matchResult.error) {
      const data = matchResult as any;
      setScore("jsos-match-score", data.match_score);
      const msEl = document.getElementById("jsos-missing-skills");
      if (msEl) msEl.textContent = String(data.missing_skills?.length || "—");
    }

    const cached = await sendMessage("GET_CACHED_ANALYSIS", { jobId });
    if (cached) {
      setScore("jsos-ats-score", cached.atsScore);
    }
  } catch {
    // Analysis failed silently
  }

  if (btn) {
    btn.textContent = "✓ Analyzed";
    btn.classList.remove("jsos-loading");
    btn.classList.add("jsos-success");
  }
}

async function checkAuthAndEnable(job: LinkedInJobData) {
  const authStatus = document.getElementById("jsos-auth-status");
  const auth = await sendMessage("AUTH_CHECK");

  if (auth?.isAuthenticated) {
    if (authStatus) {
      authStatus.textContent = `Logged in as ${auth.user?.email || "user"}`;
      authStatus.style.color = "#39FF14";
    }
    document.querySelectorAll("#jsos-actions button").forEach((btn) => {
      (btn as HTMLButtonElement).disabled = false;
    });
  } else {
    if (authStatus) {
      authStatus.textContent = "Not logged in — Open extension to login";
      authStatus.style.color = "#ff4444";
    }
  }
}

function setScore(elementId: string, value: number | null) {
  const el = document.getElementById(elementId);
  if (!el) return;
  if (value === null || value === undefined) {
    el.textContent = "—";
    return;
  }
  const score = Math.round(value);
  el.textContent = `${score}%`;
  if (score >= 80) el.style.color = "#39FF14";
  else if (score >= 60) el.style.color = "#ffaa00";
  else el.style.color = "#ff4444";
}

function sendMessage(type: string, payload?: unknown): Promise<any> {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage({ type, payload }, (response) => {
      if (chrome.runtime.lastError) {
        reject(new Error(chrome.runtime.lastError.message));
      } else {
        resolve(response);
      }
    });
  });
}

function escapeHtml(text: string): string {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function getSidebarStyles(): string {
  return `
    #jsos-sidebar-root {
      position: fixed;
      top: 0;
      right: 0;
      width: 320px;
      height: 100vh;
      z-index: 2147483647;
      font-family: 'Courier New', monospace;
      font-size: 12px;
      color: #39FF14;
      background: #000000;
      border-left: 1px solid #1b8a0a;
      box-shadow: -4px 0 20px rgba(0,0,0,0.8);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    #jsos-sidebar {
      display: flex;
      flex-direction: column;
      height: 100%;
    }
    #jsos-header {
      display: flex;
      align-items: center;
      padding: 10px 12px;
      border-bottom: 1px solid #1b8a0a;
      background: #0a0a0a;
    }
    #jsos-logo {
      font-weight: bold;
      font-size: 14px;
      color: #39FF14;
      margin-right: 8px;
    }
    #jsos-title {
      flex: 1;
      font-size: 11px;
      color: #1b8a0a;
      text-transform: uppercase;
      letter-spacing: 1px;
    }
    #jsos-close {
      background: none;
      border: 1px solid #1b8a0a;
      color: #39FF14;
      font-size: 16px;
      cursor: pointer;
      padding: 0 6px;
      line-height: 1;
    }
    #jsos-close:hover {
      background: #1b8a0a;
      color: #000;
    }
    #jsos-content {
      flex: 1;
      overflow-y: auto;
      padding: 12px;
    }
    #jsos-loading {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      height: 100%;
      gap: 12px;
      color: #1b8a0a;
    }
    .jsos-spinner {
      width: 24px;
      height: 24px;
      border: 2px solid #1b8a0a;
      border-top-color: #39FF14;
      border-radius: 50%;
      animation: jsos-spin 0.8s linear infinite;
    }
    @keyframes jsos-spin {
      to { transform: rotate(360deg); }
    }
    .jsos-job-info {
      margin-bottom: 8px;
    }
    .jsos-label {
      font-size: 9px;
      color: #1b8a0a;
      text-transform: uppercase;
      letter-spacing: 1px;
      margin-bottom: 4px;
    }
    .jsos-value {
      color: #ffffff;
      margin-bottom: 2px;
      word-break: break-word;
    }
    .jsos-title {
      font-weight: bold;
      font-size: 14px;
      color: #39FF14;
    }
    .jsos-company {
      color: #aaaaaa;
    }
    .jsos-location {
      color: #888888;
    }
    .jsos-divider {
      height: 1px;
      background: #1b8a0a;
      margin: 8px 0;
    }
    #jsos-actions {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .jsos-btn {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 8px 12px;
      font-family: 'Courier New', monospace;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      cursor: pointer;
      transition: all 0.15s;
    }
    .jsos-btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }
    .jsos-btn-primary {
      background: #1b8a0a;
      border: 1px solid #39FF14;
      color: #000;
      font-weight: bold;
    }
    .jsos-btn-primary:hover:not(:disabled) {
      background: #39FF14;
    }
    .jsos-btn-secondary {
      background: transparent;
      border: 1px solid #1b8a0a;
      color: #39FF14;
    }
    .jsos-btn-secondary:hover:not(:disabled) {
      background: #051a02;
    }
    .jsos-btn-icon {
      font-size: 14px;
      font-weight: bold;
    }
    .jsos-loading {
      opacity: 0.7;
    }
    .jsos-success {
      border-color: #39FF14 !important;
      color: #39FF14 !important;
    }
    .jsos-error {
      border-color: #ff4444 !important;
      color: #ff4444 !important;
    }
    #jsos-scores {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .jsos-score-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 4px 0;
      color: #1b8a0a;
      font-size: 11px;
    }
    .jsos-score-value {
      font-weight: bold;
      font-size: 14px;
    }
    #jsos-application-status {
      margin: 4px 0;
    }
    #jsos-status-value {
      font-size: 11px;
      color: #ffaa00;
    }
    #jsos-cover-letter-preview {
      margin-top: 4px;
    }
    #jsos-cover-letter-content {
      max-height: 120px;
      overflow-y: auto;
      font-size: 10px;
      color: #aaaaaa;
      line-height: 1.4;
    }
    #jsos-footer {
      padding: 8px 12px;
      border-top: 1px solid #1b8a0a;
      font-size: 10px;
      color: #1b8a0a;
    }
    #jsos-auth-status {
      font-size: 9px;
    }
    .jsos-clipped {
      display: -webkit-box;
      -webkit-line-clamp: 8;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
  `;
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
