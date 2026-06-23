import React, { useState, useEffect, useCallback } from "react";
import type { User, Application, AuthState } from "../types/index";

const STATUS_LABELS: Record<string, string> = {
  saved: "SAVED",
  ready: "READY",
  applied: "APPLIED",
  screening: "SCREENING",
  online_assessment: "ASSESSMENT",
  technical_round: "TECHNICAL",
  manager_round: "MANAGER",
  hr_round: "HR",
  offer: "OFFER",
  accepted: "ACCEPTED",
  rejected: "REJECTED",
  withdrawn: "WITHDRAWN",
};

interface RecentJob {
  id: string;
  title: string;
  company: string;
  status: string;
  createdAt: string;
}

function sendMessage(type: string, payload?: unknown): Promise<any> {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage({ type, payload }, (response) => {
      if (chrome.runtime.lastError) reject(new Error(chrome.runtime.lastError.message));
      else resolve(response);
    });
  });
}

export default function App() {
  const [auth, setAuth] = useState<AuthState>({
    isAuthenticated: false,
    user: null,
    accessToken: null,
    refreshToken: null,
  });
  const [tab, setTab] = useState<"login" | "dashboard">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loading, setLoading] = useState(true);
  const [recentJobs, setRecentJobs] = useState<RecentJob[]>([]);
  const [atsMetrics, setAtsMetrics] = useState({ avgScore: 0, totalAnalyzed: 0 });

  useEffect(() => {
    checkAuth();
  }, []);

  async function checkAuth() {
    try {
      const result = await sendMessage("AUTH_CHECK");
      if (result?.isAuthenticated) {
        setAuth({
          isAuthenticated: true,
          user: result.user,
          accessToken: null,
          refreshToken: null,
        });
        setTab("dashboard");
        loadDashboard();
      } else {
        setTab("login");
      }
    } catch {
      setTab("login");
    } finally {
      setLoading(false);
    }
  }

  async function loadDashboard() {
    try {
      const apps = (await sendMessage("PIPELINE_GET")) || [];
      const jobs = apps.flatMap((g: any) => g.applications || []) as Application[];
      const recent = jobs
        .sort((a: any, b: any) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
        .slice(0, 5)
        .map((a: any) => ({
          id: a.id,
          title: a.job?.role_title || "Unknown",
          company: a.job?.company_name || "Unknown",
          status: a.status,
          createdAt: a.created_at,
        }));
      setRecentJobs(recent);
    } catch {
      // silently fail
    }
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoginError("");
    setLoading(true);
    try {
      const result = await sendMessage("AUTH_LOGIN", { email, password });
      if (result?.success) {
        setAuth({
          isAuthenticated: true,
          user: result.user,
          accessToken: null,
          refreshToken: null,
        });
        setTab("dashboard");
        loadDashboard();
      } else {
        setLoginError("Login failed");
      }
    } catch (err: any) {
      setLoginError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    await sendMessage("AUTH_LOGOUT");
    setAuth({ isAuthenticated: false, user: null, accessToken: null, refreshToken: null });
    setTab("login");
    setEmail("");
    setPassword("");
  }

  function openOptions() {
    chrome.runtime.openOptionsPage();
  }

  function openPlatform() {
    chrome.tabs.create({ url: "http://localhost:3000" });
  }

  if (loading) {
    return (
      <div style={styles.container}>
        <div style={styles.loading}>LOADING...</div>
      </div>
    );
  }

  if (tab === "login") {
    return (
      <div style={styles.container}>
        <div style={styles.header}>
          <span style={styles.logo}>JSOS</span>
          <span style={styles.title}>Job Search OS</span>
        </div>
        <form onSubmit={handleLogin} style={styles.form}>
          <div style={styles.label}>EMAIL</div>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={styles.input}
            placeholder="user@example.com"
            required
          />
          <div style={{ ...styles.label, marginTop: 12 }}>PASSWORD</div>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={styles.input}
            placeholder="••••••••"
            required
          />
          {loginError && <div style={styles.error}>{loginError}</div>}
          <button type="submit" style={styles.button} disabled={loading}>
            {loading ? "SIGNING IN..." : "SIGN IN"}
          </button>
        </form>
        <div style={styles.footer}>
          <span style={styles.footerText}>Open the extension to login</span>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <span style={styles.logo}>JSOS</span>
        <span style={styles.title}>Job Search OS</span>
        <button onClick={openOptions} style={styles.settingsBtn}>⚙</button>
      </div>

      <div style={styles.userBar}>
        <span style={styles.userEmail}>{auth.user?.email || "Connected"}</span>
        <button onClick={handleLogout} style={styles.logoutBtn}>LOG OUT</button>
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>QUICK ACTIONS</div>
        <div style={styles.quickActions}>
          <button onClick={openPlatform} style={styles.actionBtn}>OPEN PLATFORM</button>
          <button onClick={() => chrome.tabs.create({ url: "https://www.linkedin.com/jobs/" })} style={styles.actionBtn}>
            LINKEDIN JOBS
          </button>
        </div>
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>RECENT APPLICATIONS</div>
        {recentJobs.length === 0 ? (
          <div style={styles.empty}>No applications yet</div>
        ) : (
          recentJobs.map((job) => (
            <div key={job.id} style={styles.jobRow}>
              <div style={styles.jobInfo}>
                <div style={styles.jobTitle}>{job.title}</div>
                <div style={styles.jobCompany}>{job.company}</div>
              </div>
              <span style={{ ...styles.statusBadge, ...getStatusColor(job.status) }}>
                {STATUS_LABELS[job.status] || job.status.toUpperCase()}
              </span>
            </div>
          ))
        )}
      </div>

      <div style={styles.footer}>
        <span style={styles.footerText}>
          {auth.isAuthenticated ? "Connected to platform" : "Disconnected"}
        </span>
      </div>
    </div>
  );
}

function getStatusColor(status: string): React.CSSProperties {
  switch (status) {
    case "saved": return { color: "#1b8a0a", borderColor: "#1b8a0a" };
    case "applied": return { color: "#44aaff", borderColor: "#44aaff" };
    case "screening":
    case "technical_round":
    case "manager_round":
    case "hr_round": return { color: "#ffaa00", borderColor: "#ffaa00" };
    case "offer": return { color: "#39FF14", borderColor: "#39FF14" };
    case "accepted": return { color: "#39FF14", borderColor: "#39FF14" };
    case "rejected":
    case "withdrawn": return { color: "#ff4444", borderColor: "#ff4444" };
    default: return { color: "#888888", borderColor: "#888888" };
  }
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: "flex",
    flexDirection: "column",
    minHeight: "400px",
    fontFamily: "'Courier New', monospace",
  },
  loading: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    height: "200px",
    fontSize: "12px",
    color: "#1b8a0a",
  },
  header: {
    display: "flex",
    alignItems: "center",
    padding: "12px 16px",
    borderBottom: "1px solid #1b8a0a",
    background: "#0a0a0a",
  },
  logo: {
    fontWeight: "bold",
    fontSize: "16px",
    color: "#39FF14",
    marginRight: "8px",
  },
  title: {
    flex: 1,
    fontSize: "12px",
    color: "#1b8a0a",
    textTransform: "uppercase" as const,
    letterSpacing: "1px",
  },
  settingsBtn: {
    background: "none",
    border: "1px solid #1b8a0a",
    color: "#1b8a0a",
    cursor: "pointer",
    fontSize: "14px",
    padding: "2px 6px",
  },
  userBar: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "8px 16px",
    borderBottom: "1px solid #0d4405",
    background: "#050505",
  },
  userEmail: {
    fontSize: "10px",
    color: "#888888",
  },
  logoutBtn: {
    background: "none",
    border: "1px solid #ff4444",
    color: "#ff4444",
    fontSize: "9px",
    padding: "2px 8px",
    cursor: "pointer",
    fontFamily: "'Courier New', monospace",
  },
  form: {
    padding: "20px 16px",
    display: "flex",
    flexDirection: "column",
  },
  label: {
    fontSize: "10px",
    color: "#1b8a0a",
    textTransform: "uppercase" as const,
    letterSpacing: "1px",
    marginBottom: "4px",
  },
  input: {
    background: "#0a0a0a",
    border: "1px solid #1b8a0a",
    color: "#39FF14",
    padding: "10px 12px",
    fontFamily: "'Courier New', monospace",
    fontSize: "13px",
    outline: "none",
    width: "100%",
  },
  button: {
    marginTop: "16px",
    background: "#1b8a0a",
    border: "1px solid #39FF14",
    color: "#000",
    padding: "10px",
    fontFamily: "'Courier New', monospace",
    fontSize: "12px",
    fontWeight: "bold",
    cursor: "pointer",
    textTransform: "uppercase" as const,
    letterSpacing: "1px",
  },
  error: {
    marginTop: "8px",
    fontSize: "10px",
    color: "#ff4444",
  },
  section: {
    padding: "12px 16px",
    borderBottom: "1px solid #0d4405",
  },
  sectionTitle: {
    fontSize: "9px",
    color: "#1b8a0a",
    textTransform: "uppercase" as const,
    letterSpacing: "1px",
    marginBottom: "8px",
  },
  quickActions: {
    display: "flex",
    gap: "8px",
  },
  actionBtn: {
    flex: 1,
    background: "transparent",
    border: "1px solid #1b8a0a",
    color: "#39FF14",
    padding: "8px",
    fontFamily: "'Courier New', monospace",
    fontSize: "10px",
    cursor: "pointer",
    textTransform: "uppercase" as const,
    letterSpacing: "0.5px",
  },
  empty: {
    fontSize: "11px",
    color: "#1b8a0a",
    fontStyle: "italic",
    padding: "8px 0",
  },
  jobRow: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "6px 0",
    borderBottom: "1px solid #050505",
  },
  jobInfo: {
    flex: 1,
    minWidth: 0,
  },
  jobTitle: {
    fontSize: "11px",
    color: "#ffffff",
    fontWeight: "bold",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },
  jobCompany: {
    fontSize: "10px",
    color: "#888888",
  },
  statusBadge: {
    fontSize: "9px",
    border: "1px solid",
    padding: "2px 6px",
    flexShrink: 0,
    marginLeft: "8px",
  },
  footer: {
    marginTop: "auto",
    padding: "8px 16px",
    borderTop: "1px solid #0d4405",
    background: "#050505",
  },
  footerText: {
    fontSize: "9px",
    color: "#1b8a0a",
  },
};
