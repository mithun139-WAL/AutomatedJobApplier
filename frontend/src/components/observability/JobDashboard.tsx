"use client";

import React, { useState, useEffect } from "react";
import { useAuth } from "@/hooks/useAuth";

interface DashboardStats {
  total_runs: number;
  status_counts: { pending: number; running: number; completed: number; failed: number };
  success_rate: number;
  avg_duration_ms: number;
  total_cost: number;
  recent_runs: RunSummary[];
}

interface RunSummary {
  id: string;
  agent_name: string;
  status: string;
  duration_ms: number | null;
  cost_usd: number;
  tokens: number;
  error_message: string | null;
  retries: number;
  created_at: string;
  completed_at: string | null;
}

interface AgentPerformance {
  agent_name: string;
  total_runs: number;
  completed_runs: number;
  failed_runs: number;
  success_rate: number;
  avg_duration_ms: number;
  avg_cost: number;
}

export default function JobDashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [agents, setAgents] = useState<AgentPerformance[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [days, setDays] = useState(7);

  useEffect(() => {
    fetchDashboard();
  }, [days]);

  async function fetchDashboard() {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/observability/dashboard?days=${days}`, {
        credentials: "include",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setStats(data);

      const agentRes = await fetch(`/api/v1/observability/agents?days=${days}`, {
        credentials: "include",
      });
      if (agentRes.ok) {
        const agentData = await agentRes.json();
        setAgents(agentData.agents || []);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-400">
        <div className="animate-spin h-8 w-8 border-2 border-indigo-500 border-t-transparent rounded-full mr-3" />
        Loading dashboard...
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-lg text-rose-400">
        Failed to load dashboard: {error}
      </div>
    );
  }

  const statusColors: Record<string, string> = {
    completed: "text-emerald-400",
    running: "text-blue-400",
    pending: "text-yellow-400",
    failed: "text-rose-400",
  };

  return (
    <div className="space-y-6">
      {/* Period selector */}
      <div className="flex items-center gap-2">
        {[1, 7, 30].map((d) => (
          <button
            key={d}
            onClick={() => setDays(d)}
            className={`px-3 py-1 text-xs rounded-full border transition-all cursor-pointer ${
              days === d
                ? "bg-indigo-600/20 border-indigo-500/40 text-indigo-300"
                : "border-slate-700 text-slate-400 hover:border-slate-500"
            }`}
          >
            {d}d
          </button>
        ))}
      </div>

      {/* Summary Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <SummaryCard label="Total Runs" value={stats.total_runs} />
          <SummaryCard
            label="Success Rate"
            value={`${stats.success_rate.toFixed(1)}%`}
            color={stats.success_rate > 80 ? "text-emerald-400" : "text-rose-400"}
          />
          <SummaryCard
            label="Avg Duration"
            value={`${(stats.avg_duration_ms / 1000).toFixed(1)}s`}
          />
          <SummaryCard
            label="Total Cost"
            value={`$${stats.total_cost.toFixed(4)}`}
            color={stats.total_cost > 1 ? "text-rose-400" : "text-emerald-400"}
          />
        </div>
      )}

      {/* Status Breakdown */}
      {stats && (
        <div className="grid grid-cols-4 gap-2">
          {Object.entries(stats.status_counts).map(([status, count]) => (
            <div
              key={status}
              className="bg-slate-900/60 border border-slate-800 rounded-lg p-3 text-center"
            >
              <div className={`text-lg font-bold ${statusColors[status] || "text-slate-400"}`}>
                {count}
              </div>
              <div className="text-xs text-slate-500 capitalize">{status}</div>
            </div>
          ))}
        </div>
      )}

      {/* Agent Performance Table */}
      {agents.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-slate-300 mb-3 uppercase tracking-wide">
            Agent Performance
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-500 uppercase">
                  <th className="text-left py-2 pr-4">Agent</th>
                  <th className="text-right py-2 px-2">Runs</th>
                  <th className="text-right py-2 px-2">Success</th>
                  <th className="text-right py-2 px-2">Failed</th>
                  <th className="text-right py-2 px-2">Rate</th>
                  <th className="text-right py-2 px-2">Avg Dur</th>
                  <th className="text-right py-2 px-2">Avg Cost</th>
                </tr>
              </thead>
              <tbody>
                {agents.map((agent) => (
                  <tr key={agent.agent_name} className="border-b border-slate-800/50 text-slate-300">
                    <td className="py-2 pr-4 font-medium">{agent.agent_name}</td>
                    <td className="text-right py-2 px-2">{agent.total_runs}</td>
                    <td className="text-right py-2 px-2 text-emerald-400">{agent.completed_runs}</td>
                    <td className="text-right py-2 px-2 text-rose-400">{agent.failed_runs}</td>
                    <td className="text-right py-2 px-2">{agent.success_rate}%</td>
                    <td className="text-right py-2 px-2">{(agent.avg_duration_ms / 1000).toFixed(1)}s</td>
                    <td className="text-right py-2 px-2">${agent.avg_cost.toFixed(6)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Recent Runs */}
      {stats && stats.recent_runs.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-slate-300 mb-3 uppercase tracking-wide">
            Recent Runs
          </h3>
          <div className="space-y-2">
            {stats.recent_runs.map((run) => (
              <div
                key={run.id}
                className="bg-slate-900/40 border border-slate-800 rounded-lg p-3"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${
                      run.status === "completed" ? "bg-emerald-400" :
                      run.status === "failed" ? "bg-rose-400" :
                      run.status === "running" ? "bg-blue-400" : "bg-yellow-400"
                    }`} />
                    <span className="text-sm font-medium text-slate-200">{run.agent_name}</span>
                    <span className={`text-xs capitalize ${statusColors[run.status]}`}>{run.status}</span>
                  </div>
                  <div className="text-xs text-slate-500">
                    {run.duration_ms ? `${(run.duration_ms / 1000).toFixed(1)}s` : "—"} · ${run.cost_usd.toFixed(6)}
                    {run.retries > 0 && <span className="ml-2 text-rose-400">retry {run.retries}</span>}
                  </div>
                </div>
                {run.error_message && (
                  <div className="mt-1 text-xs text-rose-400 truncate">{run.error_message}</div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SummaryCard({
  label,
  value,
  color,
}: {
  label: string;
  value: string | number;
  color?: string;
}) {
  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-4">
      <div className="text-xs text-slate-500 uppercase tracking-wide">{label}</div>
      <div className={`text-xl font-bold mt-1 ${color || "text-slate-100"}`}>{value}</div>
    </div>
  );
}
