"use client";

import React, { useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  Sparkles,
  Trophy,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Star,
  Zap,
  Code2,
  Rocket,
  Building2,
  ChevronRight,
  Loader2,
} from "lucide-react";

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

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  runEnhancedEvaluation,
  getHiringAgentReport,
  type HiringAgentReport,
  type CategoryScore,
  HIRE_RECOMMENDATION_CONFIG,
  getScoreColor,
} from "@/lib/api/ats";

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function ScoreRing({
  score,
  max,
  size = 80,
  label,
  icon,
}: {
  score: number;
  max: number;
  size?: number;
  label: string;
  icon: React.ReactNode;
}) {
  const pct = max > 0 ? (score / max) * 100 : 0;
  const color = getScoreColor(score, max);
  const r = (size - 12) / 2;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke="rgba(255,255,255,0.08)"
            strokeWidth={8}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={color}
            strokeWidth={8}
            strokeDasharray={`${dash} ${circ - dash}`}
            strokeLinecap="round"
            style={{ transition: "stroke-dasharray 0.8s ease" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center rotate-0">
          <span className="text-lg font-bold text-white leading-none">{score}</span>
          <span className="text-[10px] text-white/50 leading-none">/{max}</span>
        </div>
      </div>
      <div className="flex items-center gap-1 text-xs text-white/60">
        {icon}
        <span>{label}</span>
      </div>
    </div>
  );
}

function CategoryCard({
  title,
  icon,
  categoryScore,
}: {
  title: string;
  icon: React.ReactNode;
  categoryScore: CategoryScore;
}) {
  const pct = categoryScore.max > 0 ? (categoryScore.score / categoryScore.max) * 100 : 0;
  const color = getScoreColor(categoryScore.score, categoryScore.max);

  return (
    <div className="rounded-xl border border-white/[0.06] bg-white/[0.03] p-5 hover:bg-white/[0.05] transition-colors">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 text-sm font-medium text-white/80">
          {icon}
          {title}
        </div>
        <div className="text-right">
          <span className="text-xl font-bold" style={{ color }}>
            {categoryScore.score}
          </span>
          <span className="text-white/40 text-sm">/{categoryScore.max}</span>
        </div>
      </div>
      {/* Progress bar */}
      <div className="h-1.5 rounded-full bg-white/[0.08] overflow-hidden mb-3">
        <div
          className="h-full rounded-full transition-all duration-1000"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
      {categoryScore.evidence && (
        <p className="text-xs text-white/50 leading-relaxed">{categoryScore.evidence}</p>
      )}
    </div>
  );
}

function HireTag({ recommendation }: { recommendation: HiringAgentReport["hire_recommendation"] }) {
  const cfg = HIRE_RECOMMENDATION_CONFIG[recommendation] || HIRE_RECOMMENDATION_CONFIG.maybe;
  return (
    <div
      className="inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-sm font-semibold"
      style={{
        backgroundColor: `${cfg.color}20`,
        border: `1px solid ${cfg.color}40`,
        color: cfg.color,
      }}
    >
      <span>{cfg.emoji}</span>
      {cfg.label}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Launcher — form to start the evaluation
// ---------------------------------------------------------------------------

function EvaluationLauncher({
  resumeVersionId,
  jobId,
  onResult,
}: {
  resumeVersionId: string;
  jobId: string;
  onResult: (report: HiringAgentReport) => void;
}) {
  const [githubUsername, setGithubUsername] = useState("");
  const [modelOverride, setModelOverride] = useState("");

  const mutation = useMutation({
    mutationFn: () =>
      runEnhancedEvaluation({
        resume_version_id: resumeVersionId,
        job_id: jobId,
        github_username: githubUsername.trim() || undefined,
        model_override: modelOverride.trim() || undefined,
      }),
    onSuccess: (data) => onResult(data),
  });

  return (
    <div className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-8 text-center space-y-6">
      <div className="flex justify-center">
        <div className="rounded-2xl bg-gradient-to-br from-violet-500/20 to-blue-500/20 p-5 border border-violet-500/20">
          <Sparkles className="h-10 w-10 text-violet-400" />
        </div>
      </div>
      <div>
        <h2 className="text-xl font-semibold text-white mb-2">Hiring-Agent Enhanced Evaluation</h2>
        <p className="text-sm text-white/50 max-w-md mx-auto">
          Deep AI analysis powered by the interviewstreet/hiring-agent rubric. Evaluates open source
          contributions, personal projects, production experience, and technical skills.
        </p>
      </div>

      <div className="max-w-sm mx-auto space-y-3 text-left">
        <div>
          <label className="text-xs font-medium text-white/60 mb-1.5 block">
            GitHub Username <span className="text-white/30">(optional — for enrichment)</span>
          </label>
          <div className="flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.04] px-3 py-2">
            <Github className="h-4 w-4 text-white/30 flex-shrink-0" />
            <input
              id="github-username-input"
              type="text"
              placeholder="e.g. torvalds"
              value={githubUsername}
              onChange={(e) => setGithubUsername(e.target.value)}
              className="flex-1 bg-transparent text-sm text-white placeholder-white/25 outline-none"
            />
          </div>
        </div>
        <div>
          <label className="text-xs font-medium text-white/60 mb-1.5 block">
            Model Override <span className="text-white/30">(optional)</span>
          </label>
          <input
            id="model-override-input"
            type="text"
            placeholder="e.g. llama-3.3-70b-versatile"
            value={modelOverride}
            onChange={(e) => setModelOverride(e.target.value)}
            className="w-full rounded-lg border border-white/[0.08] bg-white/[0.04] px-3 py-2 text-sm text-white placeholder-white/25 outline-none"
          />
        </div>
      </div>

      {mutation.isError && (
        <div className="rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
          {(mutation.error as Error)?.message || "Evaluation failed"}
        </div>
      )}

      <button
        id="run-enhanced-ats-btn"
        onClick={() => mutation.mutate()}
        disabled={mutation.isPending}
        className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-8 py-3 text-sm font-semibold text-white shadow-lg hover:from-violet-500 hover:to-blue-500 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {mutation.isPending ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Analyzing resume…
          </>
        ) : (
          <>
            <Sparkles className="h-4 w-4" />
            Run Enhanced Analysis
          </>
        )}
      </button>
      <p className="text-xs text-white/25">
        Powered by Groq / NVIDIA NIM · ~30-60 seconds
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Full Report View
// ---------------------------------------------------------------------------

function ReportView({ report }: { report: HiringAgentReport }) {
  const totalCategory =
    report.scores.open_source.score +
    report.scores.self_projects.score +
    report.scores.production.score +
    report.scores.technical_skills.score;

  const overallColor = getScoreColor(report.total_score, 100);

  return (
    <div className="space-y-6">
      {/* Hero Score Panel */}
      <div className="rounded-2xl overflow-hidden border border-white/[0.06]">
        <div
          className="px-8 py-6"
          style={{
            background:
              "linear-gradient(135deg, rgba(124,58,237,0.15) 0%, rgba(59,130,246,0.15) 50%, rgba(16,185,129,0.08) 100%)",
          }}
        >
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6">
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-white/[0.08] p-2">
                  <Trophy className="h-5 w-5 text-amber-400" />
                </div>
                <span className="text-sm font-medium text-white/60">Hiring-Agent Score</span>
                {report.github_enriched && (
                  <div className="flex items-center gap-1 rounded-full border border-green-500/30 bg-green-500/10 px-2 py-0.5 text-xs text-green-400">
                    <Github className="h-3 w-3" />
                    GitHub enriched
                  </div>
                )}
              </div>
              <div className="flex items-end gap-3">
                <span
                  className="text-6xl font-black leading-none"
                  style={{ color: overallColor }}
                >
                  {report.total_score}
                </span>
                <span className="text-2xl text-white/30 pb-1">/100</span>
              </div>
              <HireTag recommendation={report.hire_recommendation} />
              <p className="text-sm text-white/60 max-w-lg leading-relaxed">{report.summary}</p>
            </div>

            {/* Category rings */}
            <div className="grid grid-cols-2 gap-4 flex-shrink-0">
              <ScoreRing
                score={report.scores.open_source.score}
                max={35}
                label="Open Source"
                icon={<Code2 className="h-3 w-3" />}
              />
              <ScoreRing
                score={report.scores.self_projects.score}
                max={30}
                label="Projects"
                icon={<Rocket className="h-3 w-3" />}
              />
              <ScoreRing
                score={report.scores.production.score}
                max={25}
                label="Production"
                icon={<Building2 className="h-3 w-3" />}
              />
              <ScoreRing
                score={report.scores.technical_skills.score}
                max={10}
                label="Tech Skills"
                icon={<Zap className="h-3 w-3" />}
              />
            </div>
          </div>
        </div>

        {/* Standard ATS bar */}
        <div className="border-t border-white/[0.06] bg-white/[0.02] px-8 py-4">
          <div className="flex items-center gap-6 text-sm flex-wrap">
            <div className="flex items-center gap-2">
              <span className="text-white/40">ATS Compatibility</span>
              <span className="font-semibold text-white">{report.ats_score}%</span>
            </div>
            <div className="w-px h-4 bg-white/[0.08]" />
            <div className="flex items-center gap-2">
              <span className="text-white/40">Keyword Match</span>
              <span className="font-semibold text-white">{report.keyword_match_score}%</span>
            </div>
            <div className="w-px h-4 bg-white/[0.08]" />
            <div className="flex items-center gap-2">
              <span className="text-white/40">Format Score</span>
              <span className="font-semibold text-white">{report.format_score}%</span>
            </div>
            {report.model_used && (
              <>
                <div className="w-px h-4 bg-white/[0.08]" />
                <div className="flex items-center gap-2">
                  <span className="text-white/40">Model</span>
                  <span className="font-mono text-xs text-white/60">{report.model_used}</span>
                </div>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Category Breakdown */}
      <div>
        <h2 className="text-sm font-semibold text-white/60 uppercase tracking-wider mb-3">
          Category Breakdown
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <CategoryCard
            title="Open Source Contributions"
            icon={<Code2 className="h-4 w-4 text-violet-400" />}
            categoryScore={report.scores.open_source}
          />
          <CategoryCard
            title="Self-Directed Projects"
            icon={<Rocket className="h-4 w-4 text-blue-400" />}
            categoryScore={report.scores.self_projects}
          />
          <CategoryCard
            title="Production Experience"
            icon={<Building2 className="h-4 w-4 text-emerald-400" />}
            categoryScore={report.scores.production}
          />
          <CategoryCard
            title="Technical Skills Match"
            icon={<Zap className="h-4 w-4 text-amber-400" />}
            categoryScore={report.scores.technical_skills}
          />
        </div>
      </div>

      {/* Bonus & Deductions */}
      {(report.bonus_points.total > 0 || report.deductions.total > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {report.bonus_points.total > 0 && (
            <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/[0.04] p-5">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-sm font-medium text-emerald-400">
                  <Star className="h-4 w-4" />
                  Bonus Points
                </div>
                <span className="text-lg font-bold text-emerald-400">
                  +{report.bonus_points.total}
                </span>
              </div>
              <ul className="space-y-1.5">
                {report.bonus_points.items.map((item, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-white/60">
                    <ChevronRight className="h-3 w-3 text-emerald-400 mt-0.5 flex-shrink-0" />
                    {item.reason}
                    <span className="ml-auto text-emerald-400 font-medium flex-shrink-0">
                      +{item.points}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {report.deductions.total > 0 && (
            <div className="rounded-xl border border-red-500/20 bg-red-500/[0.04] p-5">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-sm font-medium text-red-400">
                  <AlertTriangle className="h-4 w-4" />
                  Deductions
                </div>
                <span className="text-lg font-bold text-red-400">
                  -{report.deductions.total}
                </span>
              </div>
              <ul className="space-y-1.5">
                {report.deductions.items.map((item, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-white/60">
                    <ChevronRight className="h-3 w-3 text-red-400 mt-0.5 flex-shrink-0" />
                    {item.reason}
                    <span className="ml-auto text-red-400 font-medium flex-shrink-0">
                      -{item.points}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Strengths & Gaps */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {report.top_strengths.length > 0 && (
          <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-5">
            <div className="flex items-center gap-2 text-sm font-medium text-white/80 mb-3">
              <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              Top Strengths
            </div>
            <ul className="space-y-2">
              {report.top_strengths.map((s, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-white/60">
                  <div className="mt-1.5 h-1.5 w-1.5 rounded-full bg-emerald-400 flex-shrink-0" />
                  {s}
                </li>
              ))}
            </ul>
          </div>
        )}
        {report.key_gaps.length > 0 && (
          <div className="rounded-xl border border-white/[0.06] bg-white/[0.02] p-5">
            <div className="flex items-center gap-2 text-sm font-medium text-white/80 mb-3">
              <XCircle className="h-4 w-4 text-amber-400" />
              Key Gaps
            </div>
            <ul className="space-y-2">
              {report.key_gaps.map((g, i) => (
                <li key={i} className="flex items-start gap-2 text-xs text-white/60">
                  <div className="mt-1.5 h-1.5 w-1.5 rounded-full bg-amber-400 flex-shrink-0" />
                  {g}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page Entry Point
// ---------------------------------------------------------------------------

export default function ATSReportPage() {
  const router = useRouter();
  const params = useParams();
  const searchParams = useSearchParams();

  const evaluationId = searchParams.get("evaluation_id");
  const resumeVersionId = searchParams.get("resume_version_id") || (params.id as string);
  const jobId = searchParams.get("job_id") || "";

  const [liveReport, setLiveReport] = useState<HiringAgentReport | null>(null);

  // Load an existing report if evaluation_id is provided
  const { data: storedReport, isLoading } = useQuery<HiringAgentReport>({
    queryKey: ["hiring-agent-report", evaluationId],
    queryFn: () => getHiringAgentReport(evaluationId!),
    enabled: !!evaluationId && !liveReport,
  });

  const report = liveReport || storedReport;

  return (
    <div
      className="min-h-screen"
      style={{ background: "linear-gradient(135deg, #0a0a0f 0%, #0d0d1a 50%, #0a0f0a 100%)" }}
    >
      <div className="max-w-5xl mx-auto px-4 py-8 space-y-8">
        {/* Header */}
        <div className="flex items-center justify-between">
          <button
            id="ats-report-back-btn"
            onClick={() => router.back()}
            className="flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2 text-sm text-white/60 hover:text-white hover:bg-white/[0.06] transition-colors"
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </button>
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-gradient-to-br from-violet-500/20 to-blue-500/20 p-1.5 border border-violet-500/20">
              <Sparkles className="h-4 w-4 text-violet-400" />
            </div>
            <span className="text-sm font-semibold text-white">Enhanced ATS Report</span>
            <Badge variant="outline" className="border-violet-500/30 text-violet-400 text-xs">
              Hiring-Agent
            </Badge>
          </div>
          {report && (
            <button
              id="ats-report-rerun-btn"
              onClick={() => setLiveReport(null)}
              className="flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2 text-sm text-white/60 hover:text-white hover:bg-white/[0.06] transition-colors"
            >
              <TrendingUp className="h-4 w-4" />
              Re-evaluate
            </button>
          )}
        </div>

        {/* Content */}
        {isLoading ? (
          <div className="flex items-center justify-center py-32">
            <div className="text-center space-y-4">
              <Loader2 className="h-8 w-8 animate-spin text-violet-400 mx-auto" />
              <p className="text-sm text-white/40">Loading report…</p>
            </div>
          </div>
        ) : report ? (
          <ReportView report={report} />
        ) : (
          <EvaluationLauncher
            resumeVersionId={resumeVersionId}
            jobId={jobId}
            onResult={setLiveReport}
          />
        )}
      </div>
    </div>
  );
}
