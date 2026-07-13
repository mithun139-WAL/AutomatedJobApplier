import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Save,
  Sparkles,
  AlertTriangle,
  FileText,
  Globe,
  Trophy,
  Activity,
  Check,
  ChevronRight,
  TrendingUp,
  FolderPlus
} from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreGauge } from "@/components/ui/score-gauge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogFooter } from "@/components/ui/dialog";
import { toast } from "sonner";
import { evaluateInstant, finalizeDraftJob, type HiringAgentReport, HIRE_RECOMMENDATION_CONFIG, getScoreColor } from "@/lib/api/ats";

// Custom GitHub icon component because the installed version of lucide-react lacks it
const Github = ({ className }: { className?: string }) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
    className={className}
  >
    <path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4" />
    <path d="M9 19c-5 1.5-5-2.5-7-3" />
  </svg>
);


interface AtsHealthTabProps {
  resumeId: string;
  versionId?: string;
}

export function AtsHealthTab({ resumeId, versionId }: AtsHealthTabProps) {
  const queryClient = useQueryClient();

  // Input states
  const [inputMode, setInputMode] = useState<"text" | "url">("text");
  const [jobDescription, setJobDescription] = useState("");
  const [jobUrl, setJobUrl] = useState("");
  const [githubUsername, setGithubUsername] = useState("");

  // UI state
  const [isNewEvaluationMode, setIsNewEvaluationMode] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState<(HiringAgentReport & { job_id: string }) | null>(null);

  // Save Modal state
  const [showSaveDialog, setShowSaveDialog] = useState(false);
  const [companyName, setCompanyName] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [isSaved, setIsSaved] = useState(false);

  // 1. Fetch History to check if there is an existing evaluation
  const { data: historyData, isLoading: isLoadingHistory } = useQuery({
    queryKey: ["ats", "history", versionId],
    queryFn: () => api.get<any>(`/ats/evaluations/${versionId}/history`),
    enabled: !!versionId,
  });

  const latestEvaluationId = Array.isArray(historyData)
    ? historyData[historyData.length - 1]?.id
    : historyData?.evaluations?.[historyData?.evaluations?.length - 1]?.id;

  // 2. Fetch detailed pre-existing report
  const { data: evaluationDetail, isLoading: isLoadingDetail } = useQuery({
    queryKey: ["ats", "evaluation", latestEvaluationId],
    queryFn: () => api.get<any>(`/ats/evaluations/${latestEvaluationId}/hiring-agent-report`),
    enabled: !!latestEvaluationId,
  });

  // Reset states when versionId changes
  useEffect(() => {
    setEvaluationResult(null);
    setIsNewEvaluationMode(false);
    setIsSaved(false);
  }, [versionId]);

  // Determine active report
  const activeReport = evaluationResult || evaluationDetail;

  // 3. Mutation to generate instant evaluation
  const evaluateMutation = useMutation({
    mutationFn: async () => {
      if (!versionId) throw new Error("No resume version available");
      if (inputMode === "text" && !jobDescription.trim()) {
        throw new Error("Job description cannot be empty");
      }
      if (inputMode === "url" && !jobUrl.trim()) {
        throw new Error("Job URL cannot be empty");
      }
      return evaluateInstant({
        resume_version_id: versionId,
        job_description: inputMode === "text" ? jobDescription : undefined,
        job_url: inputMode === "url" ? jobUrl : undefined,
        github_username: githubUsername || undefined,
      });
    },
    onSuccess: (data) => {
      setEvaluationResult(data);
      setIsNewEvaluationMode(false);
      setIsSaved(false);
      // Try to pre-populate company and role if available in report
      setCompanyName(data.company_name || "");
      setRoleTitle(data.role_title || "");
      queryClient.invalidateQueries({ queryKey: ["ats", "history", versionId] });
      toast.success("Resume successfully evaluated!");
    },
    onError: (error: any) => {
      toast.error(`Evaluation failed: ${error.message || "Unknown error"}`);
    },
  });

  // 4. Mutation to finalize and save job record
  const saveMutation = useMutation({
    mutationFn: async () => {
      const jobId = activeReport?.job_id;
      if (!jobId) throw new Error("No job record associated with this evaluation");
      if (!companyName.trim()) throw new Error("Company name is required");
      if (!roleTitle.trim()) throw new Error("Role title is required");
      return finalizeDraftJob(jobId, companyName.trim(), roleTitle.trim());
    },
    onSuccess: () => {
      setIsSaved(true);
      setShowSaveDialog(false);
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      toast.success(`Job application at ${companyName} saved successfully!`);
    },
    onError: (error: any) => {
      toast.error(`Failed to save job: ${error.message || "Unknown error"}`);
    },
  });

  if (!versionId) {
    return (
      <div className="flex flex-col items-center justify-center h-64 border border-dashed border-border rounded-xl bg-card p-6 text-center">
        <AlertCircle className="h-8 w-8 text-secondary mb-2" />
        <p className="text-sm text-secondary font-medium">Please generate a resume version first to view ATS Health.</p>
      </div>
    );
  }

  const isLoading = isLoadingHistory || isLoadingDetail || evaluateMutation.isPending;

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-64 bg-card border border-border rounded-xl p-8 space-y-4">
        <RefreshCw className="h-8 w-8 text-primary animate-spin" />
        <div className="text-center">
          <p className="text-sm font-semibold text-foreground">Scoring Resume with Hiring Agent...</p>
          <p className="text-xs text-secondary mt-1">This might take up to a minute to process the full rubrics.</p>
        </div>
      </div>
    );
  }

  // Render Form for direct job entry if no report exists OR if user specifically clicked to evaluate a new job
  if (!activeReport || isNewEvaluationMode) {
    return (
      <div className="space-y-6 pt-4">
        <Card className="border border-border bg-card shadow-sm">
          <CardHeader>
            <CardTitle className="text-lg font-semibold flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              Analyze Resume Compatibility
            </CardTitle>
            <p className="text-xs text-secondary">
              Score this resume version against a specific job using the advanced hiring-agent evaluation pipeline.
            </p>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Input Mode Toggle Tabs */}
            <div className="flex gap-2 border-b border-border">
              <button
                type="button"
                onClick={() => setInputMode("text")}
                className={`pb-2 px-4 text-sm font-medium border-b-2 transition-all ${
                  inputMode === "text"
                    ? "border-primary text-primary"
                    : "border-transparent text-secondary hover:text-foreground"
                }`}
              >
                <div className="flex items-center gap-1.5">
                  <FileText className="h-3.5 w-3.5" />
                  Paste Description
                </div>
              </button>
              <button
                type="button"
                onClick={() => setInputMode("url")}
                className={`pb-2 px-4 text-sm font-medium border-b-2 transition-all ${
                  inputMode === "url"
                    ? "border-primary text-primary"
                    : "border-transparent text-secondary hover:text-foreground"
                }`}
              >
                <div className="flex items-center gap-1.5">
                  <Globe className="h-3.5 w-3.5" />
                  Job URL
                </div>
              </button>
            </div>

            {/* Inputs based on mode */}
            {inputMode === "text" ? (
              <div className="space-y-2">
                <label className="text-xs font-semibold text-foreground">Job Description *</label>
                <textarea
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste the full job posting description here..."
                  className="min-h-[220px] w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary font-sans"
                />
              </div>
            ) : (
              <div className="space-y-2">
                <label className="text-xs font-semibold text-foreground">Job Posting URL *</label>
                <input
                  type="url"
                  value={jobUrl}
                  onChange={(e) => setJobUrl(e.target.value)}
                  placeholder="https://example.com/jobs/senior-react-developer"
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                />
                <p className="text-[10px] text-secondary">
                  The backend scraper will automatically crawl the page details and extract descriptions.
                </p>
              </div>
            )}

            {/* Optional GitHub Username */}
            <div className="space-y-2 max-w-md">
              <label className="text-xs font-semibold text-foreground flex items-center gap-1.5">
                <Github className="h-3.5 w-3.5 text-secondary" />
                GitHub Username <span className="text-secondary font-normal">(Optional)</span>
              </label>
              <input
                type="text"
                value={githubUsername}
                onChange={(e) => setGithubUsername(e.target.value)}
                placeholder="e.g. torvalds"
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
              />
              <p className="text-[10px] text-secondary">
                Enables open-source and projects enrichment analysis if your tokens are configured.
              </p>
            </div>

            {/* Action buttons */}
            <div className="flex items-center gap-2 pt-2">
              <Button
                onClick={() => evaluateMutation.mutate()}
                disabled={evaluateMutation.isPending}
                className="flex items-center gap-2"
              >
                <RefreshCw className={`h-4 w-4 ${evaluateMutation.isPending ? "animate-spin" : ""}`} />
                Analyze & Score Resume
              </Button>

              {activeReport && (
                <button
                  type="button"
                  onClick={() => setIsNewEvaluationMode(false)}
                  className="rounded-md border border-border bg-transparent px-4 py-2 text-sm font-medium text-secondary hover:text-foreground hover:bg-muted/30 transition-colors"
                >
                  Cancel
                </button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Executive recommendation configuration
  const recCfg = activeReport.hire_recommendation
    ? HIRE_RECOMMENDATION_CONFIG[activeReport.hire_recommendation] || HIRE_RECOMMENDATION_CONFIG.maybe
    : HIRE_RECOMMENDATION_CONFIG.maybe;

  const categoryScores = activeReport.scores || {};

  const categories = [
    { key: "open_source", title: "Open Source Contributions", max: 25, icon: <Github className="h-4 w-4" /> },
    { key: "self_projects", title: "Self Projects", max: 25, icon: <Trophy className="h-4 w-4" /> },
    { key: "production", title: "Production Experience", max: 25, icon: <CheckCircle2 className="h-4 w-4" /> },
    { key: "technical_skills", title: "Technical Skills", max: 25, icon: <Sparkles className="h-4 w-4" /> },
  ];

  return (
    <div className="space-y-6 pt-4">
      {/* Top dashboard summary card */}
      <Card className="border border-border bg-card shadow-sm overflow-hidden">
        <div className="p-6 flex flex-col md:flex-row items-center md:items-stretch justify-between gap-6">
          <div className="flex flex-col md:flex-row items-center gap-6">
            <ScoreGauge score={activeReport.ats_score || 0} label="ATS Score" size="md" />
            <div className="text-center md:text-left space-y-2">
              <div className="flex flex-col md:flex-row items-center gap-2 md:gap-3">
                <h3 className="text-xl font-bold text-foreground">Hiring Agent Analysis</h3>
                <div
                  className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold"
                  style={{
                    backgroundColor: `${recCfg.color}20`,
                    border: `1px solid ${recCfg.color}40`,
                    color: recCfg.color,
                  }}
                >
                  <span>{recCfg.emoji}</span>
                  {recCfg.label}
                </div>
              </div>
              <p className="text-sm text-secondary max-w-xl leading-relaxed">
                {activeReport.summary || "No assessment summary available."}
              </p>
            </div>
          </div>
          <div className="flex flex-row md:flex-col justify-end gap-2 shrink-0 w-full md:w-auto border-t md:border-t-0 border-border pt-4 md:pt-0">
            <Button
              onClick={() => {
                setJobDescription("");
                setJobUrl("");
                setIsNewEvaluationMode(true);
              }}
              variant="outline"
              className="text-xs w-full md:w-auto"
            >
              Analyze Another Job
            </Button>
            
            {activeReport.job_id && (
              isSaved ? (
                <div className="flex items-center justify-center gap-1.5 rounded-md bg-success/15 border border-success/30 px-4 py-2 text-sm font-semibold text-success w-full md:w-auto">
                  <Check className="h-4 w-4" />
                  Saved to Jobs
                </div>
              ) : (
                <Button
                  onClick={() => setShowSaveDialog(true)}
                  className="flex items-center gap-1.5 w-full md:w-auto font-semibold"
                >
                  <Save className="h-4 w-4" />
                  Save Job Track
                </Button>
              )
            )}
          </div>
        </div>
      </Card>

      {/* Categories Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {categories.map((cat) => {
          const scoreObj = categoryScores[cat.key] || { score: 0, max: cat.max, evidence: "No evidence recorded." };
          const pct = scoreObj.max > 0 ? (scoreObj.score / scoreObj.max) * 100 : 0;
          const color = getScoreColor(scoreObj.score, scoreObj.max);

          return (
            <Card key={cat.key} className="border border-border bg-card shadow-sm hover:shadow-md transition-shadow">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm font-medium flex items-center justify-between text-foreground">
                  <span className="flex items-center gap-2">
                    {cat.icon}
                    {cat.title}
                  </span>
                  <span className="font-bold text-base" style={{ color }}>
                    {scoreObj.score}
                    <span className="text-secondary text-xs font-normal">/{scoreObj.max}</span>
                  </span>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {/* Progress bar */}
                <div className="h-2 rounded-full bg-muted overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-1000"
                    style={{ width: `${pct}%`, backgroundColor: color }}
                  />
                </div>
                {scoreObj.evidence && (
                  <p className="text-xs text-secondary leading-relaxed font-sans">{scoreObj.evidence}</p>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Strengths & Gaps */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Strengths */}
        <Card className="border border-border bg-card shadow-sm">
          <CardHeader>
            <CardTitle className="text-sm font-semibold flex items-center gap-2 text-success">
              <CheckCircle2 className="h-4 w-4" />
              Key Strengths
            </CardTitle>
          </CardHeader>
          <CardContent>
            {activeReport.top_strengths && activeReport.top_strengths.length > 0 ? (
              <ul className="space-y-2">
                {activeReport.top_strengths.map((strength: string, i: number) => (
                  <li key={i} className="flex items-start gap-2.5 text-xs text-secondary font-sans leading-relaxed">
                    <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-success" />
                    <span>{strength}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-secondary font-sans">No key strengths highlighted.</p>
            )}
          </CardContent>
        </Card>

        {/* Gaps */}
        <Card className="border border-border bg-card shadow-sm">
          <CardHeader>
            <CardTitle className="text-sm font-semibold flex items-center gap-2 text-warning">
              <AlertTriangle className="h-4 w-4" />
              Critical Gaps & Gaps to Fill
            </CardTitle>
          </CardHeader>
          <CardContent>
            {activeReport.key_gaps && activeReport.key_gaps.length > 0 ? (
              <ul className="space-y-2">
                {activeReport.key_gaps.map((gap: string, i: number) => (
                  <li key={i} className="flex items-start gap-2.5 text-xs text-secondary font-sans leading-relaxed">
                    <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-warning" />
                    <span>{gap}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-secondary font-sans">No critical gaps identified.</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Dialog for Finalizing Job Details */}
      <Dialog
        open={showSaveDialog}
        onClose={() => setShowSaveDialog(false)}
        title="Finalize Job Details"
        description="Enter the company name and role to place this under your jobs tracking section."
        className="max-w-md bg-card border border-border"
      >
        <div className="space-y-4 my-4">
          <div className="space-y-2">
            <label className="text-xs font-semibold text-foreground">Company Name *</label>
            <input
              type="text"
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="e.g. Google"
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            />
          </div>
          <div className="space-y-2">
            <label className="text-xs font-semibold text-foreground">Role Title *</label>
            <input
              type="text"
              required
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
              placeholder="e.g. Senior Frontend Engineer"
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            />
          </div>
        </div>

        <DialogFooter>
          <button
            type="button"
            onClick={() => setShowSaveDialog(false)}
            disabled={saveMutation.isPending}
            className="rounded-md border border-border bg-transparent px-4 py-2 text-sm font-medium text-secondary hover:text-foreground hover:bg-muted/30 transition-colors"
          >
            Cancel
          </button>
          <Button
            onClick={() => saveMutation.mutate()}
            disabled={saveMutation.isPending}
            className="flex items-center gap-1.5 font-semibold"
          >
            {saveMutation.isPending ? <RefreshCw className="h-4 w-4 animate-spin" /> : <FolderPlus className="h-4 w-4" />}
            Save & Add Job
          </Button>
        </DialogFooter>
      </Dialog>
    </div>
  );
}
