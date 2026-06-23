import React, { useState, useEffect } from "react";
import type { ExtensionSettings } from "../types/index";

const DEFAULT_SETTINGS: ExtensionSettings = {
  defaultResumeId: null,
  autoAnalyze: true,
  autoSave: false,
  notificationsEnabled: true,
  theme: "dark",
  apiBaseUrl: "http://localhost:8000/api/v1",
};

export default function App() {
  const [settings, setSettings] = useState<ExtensionSettings>(DEFAULT_SETTINGS);
  const [resumes, setResumes] = useState<{ id: string; name: string }[]>([]);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    loadSettings();
    loadResumes();
  }, []);

  async function loadSettings() {
    const result = await chrome.storage.sync.get("jsos_settings");
    if (result.jsos_settings) {
      setSettings({ ...DEFAULT_SETTINGS, ...result.jsos_settings });
    }
  }

  async function loadResumes() {
    try {
      const result = await sendMessage("RESUMES_LIST");
      if (Array.isArray(result)) {
        setResumes(result.map((r: any) => ({ id: r.id, name: r.name })));
      }
    } catch {
      // Not authenticated likely
    }
  }

  async function saveSettings(updates: Partial<ExtensionSettings>) {
    const newSettings = { ...settings, ...updates };
    setSettings(newSettings);
    setSaved(true);
    await chrome.storage.sync.set({ jsos_settings: newSettings });
    setTimeout(() => setSaved(false), 2000);
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>[ JSOS_OPTIONS ]</h1>
        {saved && <span style={styles.savedBadge}>SAVED</span>}
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>API CONNECTION</div>
        <div style={styles.label}>Backend URL</div>
        <input
          style={styles.input}
          value={settings.apiBaseUrl}
          onChange={(e) => saveSettings({ apiBaseUrl: e.target.value })}
          placeholder="http://localhost:8000/api/v1"
        />
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>DEFAULT RESUME</div>
        <div style={styles.label}>Select default resume for tailoring & ATS</div>
        <select
          style={styles.select}
          value={settings.defaultResumeId || ""}
          onChange={(e) => saveSettings({ defaultResumeId: e.target.value || null })}
        >
          <option value="">— None selected —</option>
          {resumes.map((r) => (
            <option key={r.id} value={r.id}>{r.name}</option>
          ))}
        </select>
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>AUTOMATION</div>
        <label style={styles.toggleRow}>
          <span>Auto-analyze jobs on LinkedIn</span>
          <input
            type="checkbox"
            checked={settings.autoAnalyze}
            onChange={(e) => saveSettings({ autoAnalyze: e.target.checked })}
            style={styles.checkbox}
          />
        </label>
        <label style={styles.toggleRow}>
          <span>Auto-save viewed jobs</span>
          <input
            type="checkbox"
            checked={settings.autoSave}
            onChange={(e) => saveSettings({ autoSave: e.target.checked })}
            style={styles.checkbox}
          />
        </label>
        <label style={styles.toggleRow}>
          <span>Enable notifications</span>
          <input
            type="checkbox"
            checked={settings.notificationsEnabled}
            onChange={(e) => saveSettings({ notificationsEnabled: e.target.checked })}
            style={styles.checkbox}
          />
        </label>
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>THEME</div>
        <label style={styles.toggleRow}>
          <span>Dark mode</span>
          <input
            type="checkbox"
            checked={settings.theme === "dark"}
            onChange={(e) => saveSettings({ theme: e.target.checked ? "dark" : "light" })}
            style={styles.checkbox}
          />
        </label>
      </div>

      <div style={styles.section}>
        <div style={styles.sectionTitle}>ACCOUNT</div>
        <button
          onClick={async () => {
            await sendMessage("AUTH_LOGOUT");
            alert("Logged out");
          }}
          style={styles.dangerBtn}
        >
          LOG OUT
        </button>
      </div>

      <div style={styles.footer}>
        <span style={styles.footerText}>Job Search OS v0.1.0</span>
      </div>
    </div>
  );
}

function sendMessage(type: string, payload?: unknown): Promise<any> {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage({ type, payload }, (response) => {
      if (chrome.runtime.lastError) reject(new Error(chrome.runtime.lastError.message));
      else resolve(response);
    });
  });
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    fontFamily: "'Courier New', monospace",
    color: "#39FF14",
    background: "#000",
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    paddingBottom: "16px",
    borderBottom: "1px solid #1b8a0a",
    marginBottom: "20px",
  },
  title: {
    fontSize: "20px",
    fontWeight: "bold",
    letterSpacing: "2px",
  },
  savedBadge: {
    fontSize: "10px",
    border: "1px solid #39FF14",
    padding: "2px 8px",
    color: "#39FF14",
  },
  section: {
    marginBottom: "24px",
    paddingBottom: "16px",
    borderBottom: "1px solid #0d4405",
  },
  sectionTitle: {
    fontSize: "10px",
    color: "#1b8a0a",
    textTransform: "uppercase",
    letterSpacing: "1px",
    marginBottom: "10px",
  },
  label: {
    fontSize: "11px",
    color: "#888888",
    marginBottom: "4px",
  },
  input: {
    width: "100%",
    background: "#0a0a0a",
    border: "1px solid #1b8a0a",
    color: "#39FF14",
    padding: "10px 12px",
    fontFamily: "'Courier New', monospace",
    fontSize: "13px",
    outline: "none",
  },
  select: {
    width: "100%",
    background: "#0a0a0a",
    border: "1px solid #1b8a0a",
    color: "#39FF14",
    padding: "10px 12px",
    fontFamily: "'Courier New', monospace",
    fontSize: "13px",
    outline: "none",
    appearance: "auto",
  },
  toggleRow: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "8px 0",
    fontSize: "13px",
    color: "#ffffff",
    cursor: "pointer",
  },
  checkbox: {
    width: "18px",
    height: "18px",
    accentColor: "#39FF14",
    cursor: "pointer",
  },
  dangerBtn: {
    background: "transparent",
    border: "1px solid #ff4444",
    color: "#ff4444",
    padding: "8px 16px",
    fontFamily: "'Courier New', monospace",
    fontSize: "11px",
    cursor: "pointer",
    textTransform: "uppercase",
  },
  footer: {
    marginTop: "32px",
    paddingTop: "16px",
    borderTop: "1px solid #0d4405",
  },
  footerText: {
    fontSize: "10px",
    color: "#1b8a0a",
  },
};
