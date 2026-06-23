"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import { X, ChevronDown, ChevronUp, AlertCircle, Clock, DollarSign, Cpu, ChevronRight, Terminal } from "lucide-react";

interface ExecutionLog {
  id: string;
  step_number: number;
  step_name: string;
  step_type: string;
  status: string;
  input_data: any;
  output_data: any;
  error_message: string | null;
  duration_ms: number | null;
  tokens_used: number | null;
  created_at: string;
}

interface LLMResponse {
  id: string;
  model_provider: string | null;
  model_name: string | null;
  system_prompt: string | null;
  user_prompt: string | null;
  response_text: string | null;
  response_json: any;
  tokens_input: number | null;
  tokens_output: number | null;
  cost_usd: number | null;
  latency_ms: number | null;
  finish_reason: string | null;
  created_at: string;
}

interface AgentRunDetail {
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
  execution_logs: ExecutionLog[];
  llm_responses: LLMResponse[];
}

interface RunDetailTerminalProps {
  runId: string;
  onClose: () => void;
}

export default function RunDetailTerminal({ runId, onClose }: RunDetailTerminalProps) {
  // Fetch detailed run data
  const { data: run, isLoading, isError } = useQuery<AgentRunDetail>({
    queryKey: ["agentRun", runId],
    queryFn: () => api.get<AgentRunDetail>(`/ai/agent-runs/${runId}`),
    enabled: !!runId,
  });

  // Collapsible panels states
  const [showInputPayload, setShowInputPayload] = useState(false);
  const [showOutputPayload, setShowOutputPayload] = useState(false);
  const [expandedLogId, setExpandedLogId] = useState<string | null>(null);
  const [expandedLlmId, setExpandedLlmId] = useState<string | null>(null);

  const formatPayload = (val: any) => {
    try {
      return JSON.stringify(val, null, 2);
    } catch {
      return String(val);
    }
  };

  const calculateDuration = () => {
    if (!run?.started_at || !run?.completed_at) return "N/A";
    const start = new Date(run.started_at).getTime();
    const end = new Date(run.completed_at).getTime();
    return `${((end - start) / 1000).toFixed(2)}s`;
  };

  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-4 z-50 backdrop-blur-xs">
      <div className="crt-monitor crt-border w-full max-w-4xl h-[85vh] bg-black flex flex-col rounded shadow-2xl relative overflow-hidden select-none">
        <div className="scanline" />

        {/* Panel Title Bar */}
        <div className="bg-[#051a02] border-b-2 border-[#39FF14] p-3 flex justify-between items-center shrink-0">
          <div className="flex items-center gap-2">
            <span className="inline-block w-2.5 h-2.5 bg-[#39FF14] rounded-full animate-pulse" />
            <h2 className="text-sm font-bold tracking-widest font-mono">
              CRYSTAL_OBSERVABILITY_PORT: {runId.substring(0, 18).toUpperCase()}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="flex items-center gap-1 text-xs border border-[#1b8a0a] hover:border-[#39FF14] hover:bg-[#2b0303] text-[#39FF14] px-2 py-0.5 transition cursor-pointer font-mono font-bold"
          >
            <X className="w-3.5 h-3.5" /> CLOSE_FEED
          </button>
        </div>

        {/* Body content */}
        <div className="flex-1 p-4 overflow-y-auto crt-scrollbar flex flex-col gap-6">
          {isLoading ? (
            <div className="flex-1 flex flex-col items-center justify-center py-12 gap-4">
              <span className="crt-cursor" />
              <div className="text-sm font-mono crt-text-glow">STABILIZING DATA LINE... READING TRACKS</div>
            </div>
          ) : isError || !run ? (
            <div className="p-8 text-center text-red-500 font-mono flex items-center justify-center gap-2">
              <AlertCircle className="w-6 h-6" /> CORRUPT STREAM: FAILED TO PARSE RUN ID.
            </div>
          ) : (
            <>
              {/* Stats Overview */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 border-b border-[#0d4405] pb-4">
                <div>
                  <div className="text-[10px] crt-text-dim uppercase tracking-wider">AGENT DEFINITION</div>
                  <div className="text-base font-bold text-[#39FF14]">{run.agent_name.toUpperCase()}</div>
                </div>
                <div>
                  <div className="text-[10px] crt-text-dim uppercase tracking-wider">STATUS / CYCLE STATE</div>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span
                      className={`inline-block px-1.5 py-0.2 border text-[10px] font-extrabold uppercase rounded ${
                        run.status === "completed"
                          ? "border-[#39FF14] text-[#39FF14]"
                          : run.status === "failed"
                          ? "border-red-500 text-red-500 animate-pulse"
                          : "border-yellow-500 text-yellow-500"
                      }`}
                    >
                      {run.status}
                    </span>
                    {run.error_message && (
                      <span className="text-xs text-red-500 max-w-[150px] truncate" title={run.error_message}>
                        ({run.error_message})
                      </span>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] crt-text-dim uppercase tracking-wider">TOTAL EXEC TIME</div>
                  <div className="text-base font-mono font-bold text-[#39FF14] flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5 inline text-[#39FF14]" /> {calculateDuration()}
                  </div>
                </div>
              </div>

              {/* Resource Cost details */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 border-b border-[#0d4405] pb-4 text-xs font-mono">
                <div>
                  <div className="crt-text-dim">INPUT TOKENS</div>
                  <div className="font-bold text-[#39FF14] mt-0.5">{run.tokens_input || 0}</div>
                </div>
                <div>
                  <div className="crt-text-dim">OUTPUT TOKENS</div>
                  <div className="font-bold text-[#39FF14] mt-0.5">{run.tokens_output || 0}</div>
                </div>
                <div>
                  <div className="crt-text-dim">TOTAL TOKENS</div>
                  <div className="font-bold text-[#39FF14] mt-0.5">{(run.tokens_input || 0) + (run.tokens_output || 0)}</div>
                </div>
                <div>
                  <div className="crt-text-dim">RESOURCE USD COST</div>
                  <div className="font-bold text-[#39FF14] mt-0.5 flex items-center">
                    <DollarSign className="w-3 h-3 text-[#39FF14]" /> {run.cost_usd ? run.cost_usd.toFixed(6) : "0.000000"}
                  </div>
                </div>
              </div>

              {/* Payload Accordions */}
              <div className="flex flex-col gap-2">
                {/* Input Payload */}
                <div className="border border-[#1b8a0a] bg-black">
                  <button
                    onClick={() => setShowInputPayload(!showInputPayload)}
                    className="w-full flex justify-between items-center p-2 text-xs font-mono font-bold hover:bg-[#051a02] transition text-[#39FF14] text-left"
                  >
                    <span>[&gt;] INPUT_PAYLOAD (CONFIG)</span>
                    {showInputPayload ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                  {showInputPayload && (
                    <pre className="p-3 bg-black text-[#1b8a0a] text-xs overflow-x-auto border-t border-[#0d4405] font-mono leading-relaxed max-h-[200px]">
                      {formatPayload(run.input_payload)}
                    </pre>
                  )}
                </div>

                {/* Output Payload */}
                <div className="border border-[#1b8a0a] bg-black">
                  <button
                    onClick={() => setShowOutputPayload(!showOutputPayload)}
                    className="w-full flex justify-between items-center p-2 text-xs font-mono font-bold hover:bg-[#051a02] transition text-[#39FF14] text-left"
                  >
                    <span>[&gt;] OUTPUT_PAYLOAD (RESULT)</span>
                    {showOutputPayload ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                  {showOutputPayload && (
                    <pre className="p-3 bg-black text-[#1b8a0a] text-xs overflow-x-auto border-t border-[#0d4405] font-mono leading-relaxed max-h-[200px]">
                      {formatPayload(run.output_payload)}
                    </pre>
                  )}
                </div>
              </div>

              {/* Execution steps */}
              <div className="flex flex-col gap-3">
                <h3 className="text-sm font-bold tracking-widest border-b border-[#39FF14] pb-1 font-mono uppercase text-[#39FF14]">
                  [ SYSTEM EXECUTION STEPS ]
                </h3>
                {run.execution_logs.length === 0 ? (
                  <div className="text-xs crt-text-dim font-mono">No execution logs registered for this run.</div>
                ) : (
                  <div className="flex flex-col gap-2">
                    {run.execution_logs
                      .sort((a, b) => a.step_number - b.step_number)
                      .map((log) => (
                        <div key={log.id} className="border border-[#0d4405] bg-black">
                          <button
                            onClick={() => setExpandedLogId(expandedLogId === log.id ? null : log.id)}
                            className="w-full flex justify-between items-center p-2 text-xs font-mono hover:bg-[#051a02] transition text-left"
                          >
                            <div className="flex items-center gap-3">
                              <span className="text-[#39FF14] font-bold">STEP {log.step_number}</span>
                              <span className="font-semibold text-white">{log.step_name}</span>
                              <span
                                className={`text-[10px] uppercase font-bold border px-1 ${
                                  log.status === "completed"
                                    ? "border-[#39FF14] text-[#39FF14]"
                                    : log.status === "failed"
                                    ? "border-red-500 text-red-500"
                                    : "border-yellow-500 text-yellow-500"
                                }`}
                              >
                                {log.status}
                              </span>
                            </div>
                            <div className="flex items-center gap-2 crt-text-dim text-[11px]">
                              <span>TYPE: {log.step_type.toUpperCase()}</span>
                              {log.duration_ms && <span>({log.duration_ms}ms)</span>}
                              {expandedLogId === log.id ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                            </div>
                          </button>
                          {expandedLogId === log.id && (
                            <div className="p-3 bg-black border-t border-[#0d4405] text-xs font-mono flex flex-col gap-2 leading-relaxed text-[#1b8a0a]">
                              {log.error_message && (
                                <div className="text-red-500 font-semibold mb-1">
                                  [CRITICAL] ERROR STATE: {log.error_message}
                                </div>
                              )}
                              {log.input_data && Object.keys(log.input_data).length > 0 && (
                                <div>
                                  <div className="text-white text-[10px] mb-0.5">STEP INPUT:</div>
                                  <pre className="p-2 bg-[#020a01] border border-[#0d4405] overflow-x-auto truncate max-h-[120px]">
                                    {formatPayload(log.input_data)}
                                  </pre>
                                </div>
                              )}
                              {log.output_data && Object.keys(log.output_data).length > 0 && (
                                <div>
                                  <div className="text-white text-[10px] mb-0.5">STEP OUTPUT:</div>
                                  <pre className="p-2 bg-[#020a01] border border-[#0d4405] overflow-x-auto truncate max-h-[120px]">
                                    {formatPayload(log.output_data)}
                                  </pre>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                  </div>
                )}
              </div>

              {/* LLM Responses Detail */}
              <div className="flex flex-col gap-3">
                <h3 className="text-sm font-bold tracking-widest border-b border-[#39FF14] pb-1 font-mono uppercase text-[#39FF14]">
                  [ ATOMIC LLM RESPONSES & PROMPTS ]
                </h3>
                {run.llm_responses.length === 0 ? (
                  <div className="text-xs crt-text-dim font-mono">No LLM queries registered for this run.</div>
                ) : (
                  <div className="flex flex-col gap-3">
                    {run.llm_responses.map((resp, i) => (
                      <div key={resp.id} className="border-2 border-[#1b8a0a] bg-black">
                        <button
                          onClick={() => setExpandedLlmId(expandedLlmId === resp.id ? null : resp.id)}
                          className="w-full flex justify-between items-center p-2.5 text-xs font-mono hover:bg-[#051a02] transition text-left"
                        >
                          <div className="flex items-center gap-3">
                            <span className="text-[#39FF14] font-bold">CALL #{i + 1}</span>
                            <span className="font-semibold text-white">{resp.model_name || "Ollama/Local"}</span>
                            <span className="text-[10px] text-yellow-500 font-bold px-1 border border-yellow-500 uppercase">
                              {resp.model_provider || "ollama"}
                            </span>
                          </div>
                          <div className="flex items-center gap-3 crt-text-dim text-[11px]">
                            {resp.cost_usd && (
                              <span className="flex items-center">
                                <DollarSign className="w-3 h-3 text-[#1b8a0a]" /> {resp.cost_usd.toFixed(5)}
                              </span>
                            )}
                            {resp.latency_ms && <span>LAT: {(resp.latency_ms / 1000).toFixed(2)}s</span>}
                            {expandedLlmId === resp.id ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                          </div>
                        </button>

                        {expandedLlmId === resp.id && (
                          <div className="p-3 bg-black border-t border-[#0d4405] text-xs font-mono flex flex-col gap-4 text-[#1b8a0a]">
                            {/* LLM details */}
                            <div className="grid grid-cols-3 gap-2 text-[10px] text-white border-b border-[#0d4405] pb-2">
                              <div>TOKENS: {resp.tokens_input || 0} In / {resp.tokens_output || 0} Out</div>
                              <div className="text-center">FINISH REASON: {resp.finish_reason || "stop"}</div>
                              <div className="text-right">CALLED AT: {new Date(resp.created_at).toLocaleTimeString()}</div>
                            </div>

                            {/* System Prompt */}
                            {resp.system_prompt && (
                              <div>
                                <div className="text-white text-[10px] font-bold uppercase mb-1 flex items-center gap-1">
                                  <Cpu className="w-3 h-3" /> SYSTEM_PROMPT (INSTR)
                                </div>
                                <pre className="p-2.5 bg-[#020a01] border border-[#0d4405] overflow-x-auto text-[#1b8a0a] max-h-[160px] whitespace-pre-wrap leading-relaxed">
                                  {resp.system_prompt}
                                </pre>
                              </div>
                            )}

                            {/* User Prompt */}
                            {resp.user_prompt && (
                              <div>
                                <div className="text-white text-[10px] font-bold uppercase mb-1 flex items-center gap-1">
                                  <Terminal className="w-3 h-3" /> USER_PROMPT (INPUT_CONTEXT)
                                </div>
                                <pre className="p-2.5 bg-[#020a01] border border-[#0d4405] overflow-x-auto text-[#1b8a0a] max-h-[220px] whitespace-pre-wrap leading-relaxed">
                                  {resp.user_prompt}
                                </pre>
                              </div>
                            )}

                            {/* Output text */}
                            {resp.response_text && (
                              <div>
                                <div className="text-white text-[10px] font-bold uppercase mb-1 flex items-center gap-1">
                                  <ChevronRight className="w-3 h-3 text-[#39FF14]" /> LLM_RESPONSE (RAW_OUTPUT)
                                </div>
                                <pre className="p-2.5 bg-[#020a01] border-2 border-[#39FF14] overflow-x-auto text-[#39FF14] text-shadow-glow max-h-[260px] whitespace-pre-wrap leading-relaxed">
                                  {resp.response_text}
                                </pre>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
