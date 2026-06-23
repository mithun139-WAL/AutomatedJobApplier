"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";

interface Job {
  id: string;
  role_title: string;
  company_name: string;
  location: string | null;
  source_url: string;
  description_md: string | null;
  created_at: string;
}

interface MatchResult {
  id: string;
  match_score: number;
  matched_skills: string[];
  missing_skills: string[];
  reasoning: string;
}

interface ATSEvalResult {
  id: string;
  ats_score: number;
  keyword_match_score: number;
  format_score: number;
  relevance_score: number;
  matched_keywords: string[];
  missing_keywords: string[];
  strengths: Record<string, any>;
  weaknesses: Record<string, any>;
  recommendations: Record<string, any>;
  passed_threshold: boolean;
}

interface ResumeVersion {
  id: string;
  version_number: number;
  status: string;
  content_markdown: string | null;
  ats_score: number | null;
  is_approved: boolean;
  created_at: string;
}

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-4 z-50 backdrop-blur-xs">
      <div className="w-full max-w-4xl h-[85vh] bg-black border border-[#39FF14] flex flex-col shadow-[0_0_16px_rgba(57,255,20,0.3)]">
        <div className="flex justify-between items-center border-b border-[#1b8a0a] p-3">
          <h2 className="text-sm font-bold text-[#39FF14] uppercase tracking-wider">{title}</h2>
          <button onClick={onClose} className="text-[#1b8a0a] hover:text-[#39FF14] text-xs cursor-pointer">CLOSE</button>
        </div>
        <div className="flex-1 p-4 overflow-y-auto font-mono text-xs text-[#39FF14]">
          {children}
        </div>
      </div>
    </div>
  );
}

function ScoreBar({ label, score }: { label: string; score: number }) {
  const color = score >= 80 ? "bg-[#39FF14]" : score >= 50 ? "bg-yellow-400" : "bg-red-500";
  return (
    <div className="flex items-center gap-2 mb-1">
      <span className="w-40 text-right text-[#1b8a0a]">{label}:</span>
      <div className="flex-1 h-4 bg-[#0d4405] rounded-sm overflow-hidden">
        <div className={`h-full ${color} transition-all`} style={{ width: `${score}%` }} />
      </div>
      <span className="w-8 text-right font-bold text-white">{score}</span>
    </div>
  );
}

function MatchReportPanel({ match, onClose }: { match: MatchResult; onClose: () => void }) {
  return (
    <Modal title="MATCH ANALYSIS REPORT" onClose={onClose}>
      <div className="space-y-4">
        <div className="border border-[#1b8a0a] p-3">
          <ScoreBar label="OVERALL MATCH" score={match.match_score} />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[#1b8a0a] font-bold mb-2">MATCHED_SKILLS</div>
            {match.matched_skills?.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {match.matched_skills.map((s: string, i: number) => (
                  <span key={i} className="bg-[#051a02] border border-[#39FF14] px-2 py-0.5 text-[10px]">{s}</span>
                ))}
              </div>
            ) : <div className="text-[#1b8a0a] italic">No matched skills data</div>}
          </div>
          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[#1b8a0a] font-bold mb-2">MISSING_SKILLS</div>
            {match.missing_skills?.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {match.missing_skills.map((s: string, i: number) => (
                  <span key={i} className="bg-[#051a02] border border-red-500 px-2 py-0.5 text-[10px]">{s}</span>
                ))}
              </div>
            ) : <div className="text-[#1b8a0a] italic">No missing skills</div>}
          </div>
        </div>
        {match.reasoning && (
          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[#1b8a0a] font-bold mb-1">AI_REASONING</div>
            <div className="text-white whitespace-pre-wrap">{match.reasoning}</div>
          </div>
        )}
      </div>
    </Modal>
  );
}

function ATSReportPanel({ evalResult, onClose }: { evalResult: ATSEvalResult; onClose: () => void }) {
  return (
    <Modal title="ATS EVALUATION REPORT" onClose={onClose}>
      <div className="space-y-4">
        <div className="border border-[#1b8a0a] p-3">
          <ScoreBar label="ATS SCORE" score={evalResult.ats_score} />
          <ScoreBar label="KEYWORD MATCH" score={evalResult.keyword_match_score} />
          <ScoreBar label="FORMAT" score={evalResult.format_score} />
          <ScoreBar label="RELEVANCE" score={evalResult.relevance_score} />
        </div>
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-green-400 font-bold mb-2">MATCHED KEYWORDS</div>
          <div className="flex flex-wrap gap-1">
            {(evalResult.matched_keywords || []).map((k: string, i: number) => (
              <span key={i} className="bg-[#051a02] border border-[#39FF14] px-2 py-0.5 text-[10px]">{k}</span>
            ))}
          </div>
        </div>
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-red-400 font-bold mb-2">MISSING KEYWORDS</div>
          <div className="flex flex-wrap gap-1">
            {(evalResult.missing_keywords || []).map((k: string, i: number) => (
              <span key={i} className="bg-[#051a02] border border-red-500 px-2 py-0.5 text-[10px]">{k}</span>
            ))}
          </div>
        </div>
        {evalResult.strengths && (
          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[#1b8a0a] font-bold mb-1">STRENGTHS</div>
            <div className="text-white">{(evalResult.strengths as any[]).map((s: any, i: number) => (
              <div key={i} className="mb-1">▸ {typeof s === "string" ? s : s?.point || JSON.stringify(s)}</div>
            ))}</div>
          </div>
        )}
        {evalResult.recommendations && (
          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[#1b8a0a] font-bold mb-1">RECOMMENDATIONS</div>
            {(evalResult.recommendations as any[]).map((r: any, i: number) => (
              <div key={i} className="border border-[#0d4405] p-2 mb-1">
                <div className="flex gap-2">
                  <span className="text-[#1b8a0a]">[{r.category}]</span>
                  <span className={`${r.priority === "critical" || r.priority === "high" ? "text-red-400" : "text-white"}`}>{r.text}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Modal>
  );
}

function VersionBrowserPanel({ jobId, onClose }: { jobId: string; onClose: () => void }) {
  const { data: versions, isLoading } = useQuery<any[]>({
    queryKey: ["job-versions", jobId],
    queryFn: () => api.get(`/jobs/${jobId}/versions`),
  });
  const [selectedVersion, setSelectedVersion] = useState<any>(null);
  const queryClient = useQueryClient();

  const approveMutation = useMutation({
    mutationFn: (versionId: string) => api.post(`/resumes/versions/${versionId}/approve`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["job-versions", jobId] });
    },
  });

  const tailors = versions || [];

  return (
    <Modal title="RESUME VERSIONS BROWSER" onClose={onClose}>
      <div className="flex gap-4 h-full">
        <div className="w-1/3 border border-[#1b8a0a] overflow-y-auto">
          <div className="text-[#1b8a0a] font-bold p-2 border-b border-[#1b8a0a]">VERSIONS</div>
          {isLoading ? <div className="p-2 text-[#1b8a0a]">Loading...</div> : (
            tailors.length === 0 ? <div className="p-2 text-[#1b8a0a] italic">No versions yet</div> :
            tailors.map((v: any) => (
              <div key={v.id} onClick={() => setSelectedVersion(v)}
                className={`p-2 border-b border-[#0d4405] cursor-pointer hover:bg-[#051a02] ${selectedVersion?.id === v.id ? "bg-[#051a02] border-l-2 border-l-[#39FF14]" : ""}`}>
                <div className="flex justify-between">
                  <span className="font-bold text-white">v{v.version_number}</span>
                  <span className={`text-[10px] ${v.is_approved ? "text-[#39FF14]" : v.ats_score ? "text-yellow-400" : "text-[#1b8a0a]"}`}>
                    {v.is_approved ? "APPROVED" : v.ats_score ? `${v.ats_score}` : v.status.toUpperCase()}
                  </span>
                </div>
                <div className="text-[10px] text-[#1b8a0a]">{new Date(v.created_at).toLocaleDateString()}</div>
              </div>
            ))
          )}
        </div>
        <div className="flex-1 border border-[#1b8a0a] overflow-y-auto p-3">
          {selectedVersion ? (
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <div>
                  <span className="font-bold text-white">v{selectedVersion.version_number}</span>
                  {selectedVersion.ats_score && <span className="ml-2 text-[#1b8a0a]">ATS: {selectedVersion.ats_score}</span>}
                </div>
                {!selectedVersion.is_approved && (
                  <Button onClick={() => approveMutation.mutate(selectedVersion.id)}
                    className="border border-[#39FF14] text-black bg-[#39FF14] hover:bg-black hover:text-[#39FF14] text-[10px] px-2 py-0.5 cursor-pointer">
                    APPROVE
                  </Button>
                )}
              </div>
              {selectedVersion.tailoring_notes && (
                <div className="border border-[#1b8a0a] p-2">
                  <div className="text-[#1b8a0a] font-bold mb-1">TAILORING NOTES</div>
                  <div className="text-white">{selectedVersion.tailoring_notes}</div>
                </div>
              )}
              {selectedVersion.content_markdown && (
                <div className="border border-[#1b8a0a] p-2">
                  <pre className="text-white whitespace-pre-wrap font-mono text-xs">{selectedVersion.content_markdown}</pre>
                </div>
              )}
            </div>
          ) : (
            <div className="text-[#1b8a0a] italic p-4 text-center">Select a version to view content</div>
          )}
        </div>
      </div>
    </Modal>
  );
}

export default function JobsPage() {
  const queryClient = useQueryClient();
  const [showAddForm, setShowAddForm] = useState(false);
  const [roleTitle, setRoleTitle] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [location, setLocation] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [importUrl, setImportUrl] = useState("");
  const [resumeVersionId, setResumeVersionId] = useState("");

  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [matchPanel, setMatchPanel] = useState<{ jobId: string; result: MatchResult } | null>(null);
  const [atsPanel, setATSPanel] = useState<{ jobId: string; result: ATSEvalResult } | null>(null);
  const [versionPanel, setVersionPanel] = useState<string | null>(null);

  const { data: jobsData, isLoading } = useQuery<any>({
    queryKey: ["jobs"],
    queryFn: () => api.get<any>("/jobs/search?q="),
  });

  const { data: resumesData } = useQuery<any>({
    queryKey: ["resumes"],
    queryFn: () => api.get<any>("/resumes"),
  });

  const createJobMutation = useMutation({
    mutationFn: async (payload: any) => api.post<any>("/jobs", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setShowAddForm(false);
      setRoleTitle(""); setCompanyName(""); setLocation(""); setSourceUrl("");
    },
  });

  const importJobMutation = useMutation({
    mutationFn: async (url: string) => api.post<any>("/jobs/import", { job_url: url }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setImportUrl("");
    },
  });

  const matchMutation = useMutation({
    mutationFn: async ({ jobId, resumeVersionId: rvId }: { jobId: string; resumeVersionId: string }) =>
      api.post<MatchResult>(`/jobs/${jobId}/match?resume_version_id=${rvId}`),
    onSuccess: (data, variables) => {
      setMatchPanel({ jobId: variables.jobId, result: data });
    },
  });

  const atsMutation = useMutation({
    mutationFn: async ({ jobId, resumeVersionId: rvId }: { jobId: string; resumeVersionId: string }) =>
      api.post<ATSEvalResult>(`/ats/evaluate-ai?job_id=${jobId}&resume_version_id=${rvId}`),
    onSuccess: (data, variables) => {
      setATSPanel({ jobId: variables.jobId, result: data });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!roleTitle || !companyName) return;
    createJobMutation.mutate({
      source: "manual",
      source_url: sourceUrl || "http://localhost",
      company_name: companyName,
      role_title: roleTitle,
      location: location || "Remote",
    });
  };

  const jobs = jobsData?.items || [];
  const resumes = resumesData || [];

  return (
    <div className="flex flex-col gap-6">
      {/* Match panel modal */}
      {matchPanel && (
        <MatchReportPanel match={matchPanel.result} onClose={() => setMatchPanel(null)} />
      )}

      {/* ATS panel modal */}
      {atsPanel && (
        <ATSReportPanel evalResult={atsPanel.result} onClose={() => setATSPanel(null)} />
      )}

      {/* Version browser modal */}
      {versionPanel && (
        <VersionBrowserPanel jobId={versionPanel} onClose={() => setVersionPanel(null)} />
      )}

      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [JOBS_DATABASE_FEED]
        </h1>
        <div className="flex gap-2">
          <Button 
            onClick={() => setShowAddForm(!showAddForm)}
            className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] hover:border-[#39FF14] font-mono text-xs px-3 py-1 cursor-pointer"
          >
            {showAddForm ? "CLOSE_FORM" : "ADD JOB"}
          </Button>
        </div>
      </div>

      {showAddForm && (
        <div className="flex gap-4">
          <form onSubmit={handleSubmit} className="border border-[#39FF14] p-4 bg-black flex flex-col gap-3 max-w-md shadow-[0_0_8px_rgba(57,255,20,0.3)]">
            <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase">
              // MANUAL ENTRY
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#1b8a0a]">ROLE_TITLE*</label>
              <input type="text" value={roleTitle} onChange={(e) => setRoleTitle(e.target.value)}
                placeholder="e.g. Senior Frontend Engineer"
                className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none" required />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#1b8a0a]">COMPANY_NAME*</label>
              <input type="text" value={companyName} onChange={(e) => setCompanyName(e.target.value)}
                placeholder="e.g. Google"
                className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none" required />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#1b8a0a]">LOCATION</label>
              <input type="text" value={location} onChange={(e) => setLocation(e.target.value)}
                placeholder="e.g. San Francisco, CA"
                className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none" />
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#1b8a0a]">SOURCE_URL</label>
              <input type="text" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="e.g. https://careers.google.com/..."
                className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none" />
            </div>
            <Button type="submit" disabled={createJobMutation.isPending}
              className="border border-[#39FF14] text-black bg-[#39FF14] hover:bg-black hover:text-[#39FF14] font-mono text-xs py-1 mt-2 cursor-pointer">
              {createJobMutation.isPending ? "WRITING..." : "COMMIT_RECORD"}
            </Button>
          </form>

          <form onSubmit={(e) => { e.preventDefault(); importJobMutation.mutate(importUrl); }} 
            className="border border-[#1b8a0a] p-4 bg-black flex flex-col gap-3 max-w-md">
            <div className="text-xs text-[#39FF14] font-bold border-b border-[#1b8a0a] pb-1 uppercase">
              // IMPORT FROM URL
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-[10px] text-[#1b8a0a]">JOB_URL*</label>
              <input type="text" value={importUrl} onChange={(e) => setImportUrl(e.target.value)}
                placeholder="e.g. https://careers.google.com/jobs/..."
                className="bg-black border border-[#1b8a0a] text-[#39FF14] p-1 font-mono text-xs focus:border-[#39FF14] outline-none" required />
            </div>
            <Button type="submit" disabled={importJobMutation.isPending}
              className="border border-[#39FF14] text-black bg-[#39FF14] hover:bg-black hover:text-[#39FF14] font-mono text-xs py-1 mt-2 cursor-pointer">
              {importJobMutation.isPending ? "SCRAPING..." : "SCRAPE & IMPORT"}
            </Button>
          </form>
        </div>
      )}

      <div className="mt-4">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-[#39FF14] font-mono">LOADING...</div>
        ) : jobs.length === 0 ? (
          <div className="p-8 text-center bg-black border border-[#1b8a0a] shadow-[0_0_8px_rgba(57,255,20,0.2)]">
            <h2 className="text-xl font-bold text-[#39FF14] uppercase tracking-wider">EMPTY</h2>
            <p className="mt-2 text-xs text-[#1b8a0a]">No jobs found. Add one to get started.</p>
          </div>
        ) : (
          <div className="border border-[#1b8a0a] bg-black overflow-x-auto">
            <table className="w-full text-left text-xs font-mono border-collapse">
              <thead>
                <tr className="bg-[#051a02] border-b-2 border-[#39FF14]">
                  <th className="p-2 border-b border-[#39FF14]">ROLE</th>
                  <th className="p-2 border-b border-[#39FF14]">COMPANY</th>
                  <th className="p-2 border-b border-[#39FF14]">LOCATION</th>
                  <th className="p-2 border-b border-[#39FF14]">ACTIONS</th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job: Job) => (
                  <tr key={job.id} className="border-b border-[#0d4405] hover:bg-[#051a02]">
                    <td className="p-2 font-bold text-white">{job.role_title}</td>
                    <td className="p-2">{job.company_name}</td>
                    <td className="p-2">{job.location || "Remote"}</td>
                    <td className="p-2">
                      <div className="flex gap-1 flex-wrap">
                        <select value={resumeVersionId} onChange={(e) => setResumeVersionId(e.target.value)}
                          className="bg-black border border-[#1b8a0a] text-[#39FF14] text-[10px] p-0.5 outline-none max-w-[120px]">
                          <option value="">Select resume...</option>
                          {resumes.map((r: any) => (
                            <option key={r.id} value={r.base_version_id || ""}>{r.name}</option>
                          ))}
                        </select>
                        <Button onClick={() => {
                          if (!resumeVersionId) return;
                          matchMutation.mutate({ jobId: job.id, resumeVersionId });
                        }} disabled={matchMutation.isPending || !resumeVersionId}
                          className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] text-[10px] px-1.5 py-0.5 cursor-pointer">
                          MATCH
                        </Button>
                        <Button onClick={() => {
                          if (!resumeVersionId) return;
                          atsMutation.mutate({ jobId: job.id, resumeVersionId });
                        }} disabled={atsMutation.isPending || !resumeVersionId}
                          className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] text-[10px] px-1.5 py-0.5 cursor-pointer">
                          ATS
                        </Button>
                        <Button onClick={() => setVersionPanel(job.id)}
                          className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] text-[10px] px-1.5 py-0.5 cursor-pointer">
                          VERSIONS
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
