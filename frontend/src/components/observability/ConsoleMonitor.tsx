"use client";

import React, { useState, useEffect, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { Terminal, RefreshCw, Cpu, Database, CpuIcon, AlertCircle, Info, ChevronRight } from "lucide-react";
import RunDetailTerminal from "./RunDetailTerminal";

interface AgentRun {
  id: string;
  agent_name: string;
  status: string;
  input_payload: any;
  output_payload: any;
  error_message: string | null;
  cost_usd: number | null;
  tokens_input: number | null;
  tokens_output: number | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

interface AgentRunListResponse {
  items: AgentRun[];
  total: number;
  page: number;
  pages: number;
  size: number;
}

interface Agent {
  id: string;
  name: string;
  display_name: string;
  description: string | null;
  category: string;
  version: string;
  is_active: boolean;
}

export default function ConsoleMonitor() {
  const queryClient = useQueryClient();
  
  // States
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [agentFilter, setAgentFilter] = useState("ALL");
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  
  // CLI Command States
  const [cliInput, setCliInput] = useState("");
  const [cliHistory, setCliHistory] = useState<string[]>([
    "CRYSTAL SYSTEM DIAGNOSTIC INTERFACE V5.340",
    "ENTER 'help' FOR AVAILABLE SYSTEM COMMANDS.",
    "READY FOR COMMANDS..."
  ]);
  const cliEndRef = useRef<HTMLDivElement>(null);
  
  // Auto-refresh state
  const [autoRefresh, setAutoRefresh] = useState(true);
  
  // System Metrics States (simulated)
  const [cpuUsage, setCpuUsage] = useState(12);
  const [ramUsage, setRamUsage] = useState(4.8);
  
  // Heartbeat pulsing effect
  const [heartbeatPulse, setHeartbeatPulse] = useState(true);

  // Fetch runs list
  const { data: runsData, isLoading: runsLoading, isError: runsError, refetch } = useQuery<AgentRunListResponse>({
    queryKey: ["agentRuns", page, statusFilter, agentFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      params.append("page", page.toString());
      params.append("limit", "10");
      if (statusFilter !== "ALL") params.append("status", statusFilter.toLowerCase());
      if (agentFilter !== "ALL") params.append("agent_name", agentFilter);
      return api.get<AgentRunListResponse>(`/ai/agent-runs?${params.toString()}`);
    },
    refetchInterval: autoRefresh ? 4000 : false,
  });

  // Fetch agents list
  const { data: agentsData } = useQuery<Agent[]>({
    queryKey: ["agents"],
    queryFn: () => api.get<Agent[]>("/ai/agents"),
  });

  // Mock Trigger Run Mutation
  const triggerAgentMutation = useMutation({
    mutationFn: async (agentName: string) => {
      let endpoint = `/ai/agents/job-scrape`;
      let payload: any = { raw_text: "Software Engineer at Google, Silicon Valley, CA. 3+ years experience TypeScript/React/Next.js." };
      
      if (agentName === "resume_tailor") {
        endpoint = `/ai/agents/resume-tailor`;
        payload = {
          job_description: "Frontend Developer role with React and Tailwind",
          master_resume: "Experienced engineer with JavaScript expertise",
        };
      } else if (agentName === "ats_evaluator") {
        endpoint = `/ai/agents/ats-evaluate`;
        payload = {
          job_description: "Frontend Developer role with React and Tailwind",
          resume_content: "Experienced engineer with JavaScript expertise",
        };
      } else if (agentName === "job_matcher") {
        endpoint = `/ai/agents/job-match`;
        payload = {
          job_description: "Frontend Developer role with React and Tailwind",
          resume_content: "Experienced engineer with JavaScript expertise",
        };
      }

      return api.post<any>(endpoint, payload);
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["agentRuns"] });
      addCliOutput(`SUCCESS: Triggered agent run successfully. Input logged.`);
    },
    onError: (err: any) => {
      addCliOutput(`ERROR: Execution failed: ${err.message || err}`);
    }
  });

  // Pulse effect simulation
  useEffect(() => {
    const pulseInterval = setInterval(() => {
      setHeartbeatPulse(prev => !prev);
    }, 1200);

    const statsInterval = setInterval(() => {
      // Simulate micro-fluctuations in CPU/RAM usage
      setCpuUsage(Math.floor(8 + Math.random() * 20));
      setRamUsage(parseFloat((4.2 + Math.random() * 1.2).toFixed(1)));
    }, 3000);

    return () => {
      clearInterval(pulseInterval);
      clearInterval(statsInterval);
    };
  }, []);

  // CLI scrolling helper
  useEffect(() => {
    cliEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [cliHistory]);

  const addCliOutput = (msg: string) => {
    setCliHistory(prev => [...prev, msg]);
  };

  // CLI Input Submit
  const handleCliSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!cliInput.trim()) return;

    const command = cliInput.trim().toLowerCase();
    setCliHistory(prev => [...prev, `CRYSTAL:\\> ${cliInput}`]);
    setCliInput("");

    const args = command.split(" ");
    const cmd = args[0];

    if (cmd === "help") {
      addCliOutput("AVAILABLE SYSTEM COMMANDS:");
      addCliOutput("  help                     Display command guide.");
      addCliOutput("  status                   Print system and Ollama diagnostics.");
      addCliOutput("  clear                    Clear output cache.");
      addCliOutput("  trigger <agent_name>     Execute target agent. Names: resume_tailor, ats_evaluator, job_scraper");
      addCliOutput("  refresh                  Invalidate data cache and refetch.");
      addCliOutput("  reboot                   Initiate hardware reset sequence.");
    } else if (cmd === "status") {
      addCliOutput("--- SYSTEM STATS ---");
      addCliOutput(`CPU CORES: 8x APPLE M3 PRO`);
      addCliOutput(`CPU CURRENT LOAD: ${cpuUsage}%`);
      addCliOutput(`RAM ALLOCATED: ${ramUsage}GB / 18.0GB`);
      addCliOutput("OLLAMA HOST: http://localhost:11434");
      addCliOutput("MODELS DEPLOYED:");
      addCliOutput(" - llama3.1:8b        [ACTIVE] [VRAM: 6.2GB]");
      addCliOutput(" - qwen2.5:32b        [READY]  [VRAM: 21.0GB]");
      addCliOutput(" - nomic-embed-text   [READY]  [VRAM: 1.8GB]");
      addCliOutput("DATABASE STATUS: CONNECTED (jobsearch_db)");
      addCliOutput("--- END DIAGNOSTICS ---");
    } else if (cmd === "clear") {
      setCliHistory([]);
    } else if (cmd === "refresh") {
      addCliOutput("INVALIDATING CACHE...");
      queryClient.invalidateQueries({ queryKey: ["agentRuns"] });
      addCliOutput("REFETCHING DATA STREAM... OK.");
    } else if (cmd === "trigger") {
      const targetAgent = args[1];
      if (!targetAgent) {
        addCliOutput("ERROR: Missing agent name. Format: trigger <agent_name>");
      } else if (["resume_tailor", "ats_evaluator", "job_scraper", "job_matcher"].includes(targetAgent)) {
        addCliOutput(`INITIATING EXECUTION FLOW FOR: ${targetAgent.toUpperCase()}...`);
        triggerAgentMutation.mutate(targetAgent);
      } else {
        addCliOutput(`ERROR: Unknown agent '${targetAgent}'. Check available list.`);
      }
    } else if (cmd === "reboot") {
      addCliOutput("PREPARING HARDWARE RESET...");
      addCliOutput("DISCONNECTING TERMINAL FEED...");
      addCliOutput("BOOTING KERNEL SYSTEM CONSOLE...");
      setTimeout(() => {
        setCliHistory([
          "Version 5.340",
          "MACINTOSH OS CODENAME: (Crystal)",
          "BOOT SEQUENCE INITIATED...",
          "LOADING PLUGINS AND SYSTEM DOMAINS... OK.",
          "OLLAMA CLIENT ESTABLISHED AT LOCALHOST:11434.",
          "READY FOR INPUT."
        ]);
      }, 1500);
    } else {
      addCliOutput(`COMMAND NOT RECOGNIZED: '${cmd}'. TYPE 'help' FOR LIST.`);
    }
  };

  return (
    <div className="crt-monitor p-6 w-full h-full min-h-[calc(100vh-5rem)] border-2 border-[#39FF14] crt-scrollbar rounded-md flex flex-col gap-6 select-none relative z-10">
      <div className="scanline" />
      
      {/* Reto Macintosh Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center border-b border-[#39FF14] pb-4 gap-2">
        <div>
          <div className="text-xs crt-text-dim">MACINTOSH OS CONSOLE</div>
          <h1 className="text-3xl font-extrabold tracking-widest crt-text-glow">CODENAME: CRYSTAL</h1>
        </div>
        <div className="text-right flex flex-col items-end">
          <div className="text-xs crt-text-dim">SYSTEM: V5.340 | MODEL: RANGER</div>
          <div className="flex items-center gap-2 mt-1">
            <span className={`inline-block w-2.5 height-2.5 rounded-full ${heartbeatPulse ? 'bg-[#39FF14] shadow-[0_0_8px_#39FF14]' : 'bg-[#1b8a0a]'} w-2.5 h-2.5`} />
            <span className="text-sm tracking-widest font-bold">CRYSTAL_MONITOR_ACTIVE</span>
          </div>
        </div>
      </div>

      {/* Diagnostics Panel */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="crt-border-dim p-3 bg-black flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs crt-text-dim">
            <span>CPU UTILIZATION</span>
            <Cpu className="w-4 h-4 text-[#39FF14]" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold font-mono text-[#39FF14]">{cpuUsage}%</span>
            <span className="text-xs crt-text-dim">CORE_M3_PRO</span>
          </div>
          <div className="w-full bg-[#0d4405] h-1.5 mt-2 rounded overflow-hidden">
            <div className="bg-[#39FF14] h-full shadow-[0_0_4px_#39FF14]" style={{ width: `${cpuUsage}%` }} />
          </div>
        </div>

        <div className="crt-border-dim p-3 bg-black flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs crt-text-dim">
            <span>RAM ALLOCATED</span>
            <Database className="w-4 h-4 text-[#39FF14]" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold font-mono text-[#39FF14]">{ramUsage}GB</span>
            <span className="text-xs crt-text-dim">OF 18.0GB</span>
          </div>
          <div className="w-full bg-[#0d4405] h-1.5 mt-2 rounded overflow-hidden">
            <div className="bg-[#39FF14] h-full shadow-[0_0_4px_#39FF14]" style={{ width: `${(ramUsage / 18.0) * 100}%` }} />
          </div>
        </div>

        <div className="crt-border-dim p-3 bg-black flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs crt-text-dim">
            <span>OLLAMA PROVIDER</span>
            <Database className="w-4 h-4 text-[#39FF14]" />
          </div>
          <div className="mt-2">
            <div className="text-xl font-bold font-mono text-[#39FF14]">ACTIVE</div>
            <div className="text-[10px] crt-text-dim font-mono tracking-tight mt-1 overflow-hidden truncate">
              HOST: localhost:11434 (LLAMA3)
            </div>
          </div>
        </div>

        <div className="crt-border-dim p-3 bg-black flex flex-col justify-between">
          <div className="flex items-center justify-between text-xs crt-text-dim">
            <span>RUN STATS</span>
            <Terminal className="w-4 h-4 text-[#39FF14]" />
          </div>
          <div className="mt-2 flex items-baseline justify-between">
            <div>
              <div className="text-xl font-bold font-mono text-[#39FF14]">
                {runsData?.total || 0}
              </div>
              <span className="text-[10px] crt-text-dim">TOTAL AGENT EXEC</span>
            </div>
            <div className="text-right">
              <div className="text-sm font-mono text-[#39FF14]">
                ${runsData?.items.reduce((acc, curr) => acc + (curr.cost_usd || 0), 0).toFixed(4) || "0.0000"}
              </div>
              <span className="text-[10px] crt-text-dim">EST. INFRA COST</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Workspace: Left table, Right command CLI */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1">
        {/* Runs List */}
        <div className="lg:col-span-2 crt-border p-4 bg-black flex flex-col gap-4 min-h-[350px]">
          <div className="flex justify-between items-center border-b border-[#39FF14] pb-2">
            <h2 className="text-lg font-bold tracking-widest flex items-center gap-2">
              <Terminal className="w-4 h-4" /> RECENT AGENT LOGS
            </h2>
            <div className="flex items-center gap-3">
              {/* Filter selects */}
              <select
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setPage(1);
                }}
                className="bg-black border border-[#1b8a0a] text-xs text-[#39FF14] p-1 outline-none font-mono focus:border-[#39FF14]"
              >
                <option value="ALL">STATUS: ALL</option>
                <option value="PENDING">PENDING</option>
                <option value="RUNNING">RUNNING</option>
                <option value="COMPLETED">COMPLETED</option>
                <option value="FAILED">FAILED</option>
              </select>

              <select
                value={agentFilter}
                onChange={(e) => {
                  setAgentFilter(e.target.value);
                  setPage(1);
                }}
                className="bg-black border border-[#1b8a0a] text-xs text-[#39FF14] p-1 outline-none font-mono focus:border-[#39FF14]"
              >
                <option value="ALL">AGENT: ALL</option>
                {agentsData?.map((a) => (
                  <option key={a.id} value={a.name}>
                    {a.display_name}
                  </option>
                ))}
                <option value="resume_tailor">Resume Tailor</option>
                <option value="ats_evaluator">ATS Evaluator</option>
                <option value="job_scraper">Job Scraper</option>
                <option value="job_matcher">Job Matcher</option>
              </select>

              <button
                onClick={() => refetch()}
                className="p-1 border border-[#1b8a0a] hover:border-[#39FF14] text-[#39FF14] cursor-pointer hover:bg-[#051a02] transition"
                title="Refresh Cache"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${runsLoading ? "animate-spin" : ""}`} />
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-x-auto crt-scrollbar">
            {runsLoading ? (
              <div className="p-8 text-center text-sm font-mono crt-text-glow">
                READING AGENT RUN DATA STREAMS...
              </div>
            ) : runsError ? (
              <div className="p-8 text-center text-sm font-mono text-red-500 flex items-center justify-center gap-2">
                <AlertCircle className="w-5 h-5" /> ERROR: DATA FETCH DEGRADED.
              </div>
            ) : runsData?.items.length === 0 ? (
              <div className="p-8 text-center text-sm font-mono crt-text-dim">
                NO REGISTERED RUNS FOUND IN STREAM.
              </div>
            ) : (
              <table className="w-full text-left text-xs font-mono border-collapse">
                <thead>
                  <tr className="crt-grid-header">
                    <th className="p-2 border-b border-[#39FF14]">RUN ID</th>
                    <th className="p-2 border-b border-[#39FF14]">AGENT NAME</th>
                    <th className="p-2 border-b border-[#39FF14]">STATUS</th>
                    <th className="p-2 border-b border-[#39FF14] text-right">COST (USD)</th>
                    <th className="p-2 border-b border-[#39FF14] text-right">CREATED AT</th>
                  </tr>
                </thead>
                <tbody>
                  {runsData?.items.map((run) => (
                    <tr
                      key={run.id}
                      onClick={() => setSelectedRunId(run.id)}
                      className={`hover:bg-[#051a02] cursor-pointer transition border-b border-[#0d4405] ${selectedRunId === run.id ? 'bg-[#0a3304]' : ''}`}
                    >
                      <td className="p-2 font-mono text-xs text-[#39FF14] truncate max-w-[80px]">
                        {run.id.substring(0, 8)}...
                      </td>
                      <td className="p-2 font-bold tracking-tight">{run.agent_name}</td>
                      <td className="p-2">
                        <span
                          className={`font-extrabold px-1.5 py-0.5 rounded text-[10px] uppercase border ${
                            run.status === "completed"
                              ? "border-[#39FF14] text-[#39FF14] bg-[#051a02]"
                              : run.status === "failed"
                              ? "border-red-500 text-red-500 bg-[#2b0303] animate-pulse"
                              : "border-yellow-500 text-yellow-500 bg-[#292203]"
                          }`}
                        >
                          {run.status}
                        </span>
                      </td>
                      <td className="p-2 text-right font-mono text-[#39FF14]">
                        ${run.cost_usd ? run.cost_usd.toFixed(5) : "0.00000"}
                      </td>
                      <td className="p-2 text-right crt-text-dim">
                        {new Date(run.created_at).toLocaleTimeString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* Pagination controls */}
          <div className="flex justify-between items-center border-t border-[#1b8a0a] pt-3 text-xs">
            <span className="crt-text-dim">
              PAGE {runsData?.page || 1} OF {runsData?.pages || 1} ({runsData?.total || 0} TOTAL RUNS)
            </span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage(p => Math.max(1, p - 1))}
                className="px-2 py-1 border border-[#1b8a0a] hover:border-[#39FF14] text-[#39FF14] disabled:opacity-30 disabled:pointer-events-none cursor-pointer transition font-mono"
              >
                &lt;&lt; PREV
              </button>
              <button
                disabled={page >= (runsData?.pages || 1)}
                onClick={() => setPage(p => p + 1)}
                className="px-2 py-1 border border-[#1b8a0a] hover:border-[#39FF14] text-[#39FF14] disabled:opacity-30 disabled:pointer-events-none cursor-pointer transition font-mono"
              >
                NEXT &gt;&gt;
              </button>
            </div>
          </div>
        </div>

        {/* Command CLI Console */}
        <div className="crt-border p-4 bg-black flex flex-col justify-between gap-4">
          <div className="border-b border-[#39FF14] pb-2 flex justify-between items-center">
            <h2 className="text-sm font-bold tracking-widest flex items-center gap-1.5">
              <Terminal className="w-4 h-4" /> COMMAND CONSOLE
            </h2>
            <div className="text-[10px] crt-text-dim font-mono">
              AUTO-POLL: 4s
            </div>
          </div>

          {/* CLI Logs Screen */}
          <div className="flex-1 min-h-[220px] bg-black border border-[#0d4405] p-3 text-xs font-mono crt-scrollbar overflow-y-auto max-h-[300px]">
            {cliHistory.map((line, index) => (
              <div key={index} className="mb-1.5 leading-relaxed break-all">
                {line}
              </div>
            ))}
            <div ref={cliEndRef} />
          </div>

          {/* CLI Prompt Bar */}
          <form onSubmit={handleCliSubmit} className="flex gap-2 border border-[#1b8a0a] focus-within:border-[#39FF14] p-1 bg-black items-center">
            <span className="text-xs font-mono font-bold pl-1 shrink-0 text-[#39FF14]">CRYSTAL:\&gt;</span>
            <input
              type="text"
              value={cliInput}
              onChange={(e) => setCliInput(e.target.value)}
              placeholder="type commands here..."
              className="bg-transparent border-none outline-none font-mono text-xs text-[#39FF14] flex-1 p-1 caret-[#39FF14]"
              autoComplete="off"
            />
            <span className="crt-cursor shrink-0 mr-1" />
          </form>
        </div>
      </div>

      {/* Observability Detail Panel */}
      {selectedRunId && (
        <RunDetailTerminal
          runId={selectedRunId}
          onClose={() => setSelectedRunId(null)}
        />
      )}
    </div>
  );
}
