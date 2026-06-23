"use client";

import React, { useState } from "react";
import JobDashboard from "@/components/observability/JobDashboard";
import ConsoleMonitor from "@/components/observability/ConsoleMonitor";
import "./terminal.css";

type Tab = "dashboard" | "terminal";

export default function ObservabilityPage() {
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");

  return (
    <div className="w-full min-h-[calc(100vh-4rem)] bg-black p-4 crt-scrollbar">
      {/* Tab Navigation */}
      <div className="flex gap-4 mb-6 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab("dashboard")}
          className={`text-sm font-medium transition-colors cursor-pointer pb-2 -mb-2.5 ${
            activeTab === "dashboard"
              ? "text-indigo-400 border-b-2 border-indigo-400"
              : "text-slate-500 hover:text-slate-300"
          }`}
        >
          Job Dashboard
        </button>
        <button
          onClick={() => setActiveTab("terminal")}
          className={`text-sm font-medium transition-colors cursor-pointer pb-2 -mb-2.5 ${
            activeTab === "terminal"
              ? "text-indigo-400 border-b-2 border-indigo-400"
              : "text-slate-500 hover:text-slate-300"
          }`}
        >
          Terminal Monitor
        </button>
      </div>

      {activeTab === "dashboard" ? <JobDashboard /> : <ConsoleMonitor />}
    </div>
  );
}
