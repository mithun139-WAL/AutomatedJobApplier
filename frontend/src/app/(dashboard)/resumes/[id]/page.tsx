"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, FileText, Calendar, CheckCircle2, XCircle, Sparkles, Edit3, Save, X, Target } from "lucide-react";
import Link from "next/link";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { ScoreGauge } from "@/components/ui/score-gauge";
import { SkillsMatrix } from "@/components/ui/skills-matrix";
import { TailorResumeModal } from "@/components/resumes/TailorResumeModal";
import { VersionHistory } from "@/components/resumes/VersionHistory";
import { AtsHealthTab } from "@/components/resumes/AtsHealthTab";

interface ResumeDetail {
  id: string;
  name: string;
  parsing_status: string;
  is_default: boolean;
  content_markdown: string | null;
  created_at: string;
  updated_at: string;
  base_version_id?: string;
  files?: { id: string; file_type: string; file_size: number | null; is_primary: boolean; created_at: string }[];
  versions?: { id: string; version_number: number; status: string; ats_score: number | null; created_at: string }[];
}

export default function ResumeDetailPage() {
  const params = useParams();
  const router = useRouter();
  const resumeId = params.id as string;
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState("overview");

  const { data: resume, isLoading } = useQuery<ResumeDetail>({
    queryKey: ["resume", resumeId],
    queryFn: () => api.get(`/resumes/${resumeId}`),
    enabled: !!resumeId,
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.delete(`/resumes/${resumeId}`),
    onSuccess: () => router.push("/resumes"),
  });

  const updateMutation = useMutation({
    mutationFn: (content_markdown: string) => api.put(`/resumes/${resumeId}`, { content_markdown }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resume", resumeId] });
      setIsEditing(false);
    },
  });

  const [isEditing, setIsEditing] = useState(false);
  const [editContent, setEditContent] = useState("");
  const [showTailorModal, setShowTailorModal] = useState(false);

  const handleEdit = () => {
    setEditContent(resume?.content_markdown || "");
    setIsEditing(true);
  };

  if (isLoading) return <div className="p-8"><LoadingSkeleton variant="card" lines={10} /></div>;
  if (!resume) return <div className="p-8 text-sm text-secondary">Resume not found</div>;

  const primaryFile = resume.files?.find((f) => f.is_primary) || resume.files?.[0];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => router.back()} className="rounded-md p-1 text-secondary hover:text-foreground transition-colors">
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-semibold text-foreground">{resume.name}</h1>
              {resume.is_default && <Badge variant="success">Default</Badge>}
              <Badge variant={resume.parsing_status === "completed" ? "success" : "warning"}>
                {resume.parsing_status}
              </Badge>
            </div>
            <p className="text-sm text-secondary mt-1">
              Updated {new Date(resume.updated_at).toLocaleDateString()}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {resume.versions && resume.versions.length > 0 && (
            <Link
              id="enhanced-ats-btn"
              href={`/resumes/${resumeId}/ats-report?resume_version_id=${resume.versions[0].id}`}
              className="flex items-center gap-2 rounded-md border border-primary/40 bg-primary/10 px-3 py-1.5 text-sm font-medium text-primary hover:bg-primary/20 transition-colors"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Enhanced ATS
            </Link>
          )}
          <button
            className="flex items-center gap-2 rounded-md border border-primary/40 bg-primary/10 px-3 py-1.5 text-sm font-medium text-primary hover:bg-primary/20 transition-colors"
            onClick={() => setShowTailorModal(true)}
          >
            <Target className="h-3.5 w-3.5" />
            Tailor for Job
          </button>
          <button
            onClick={() => deleteMutation.mutate()}
            className="rounded-md border border-border px-3 py-1.5 text-sm text-error hover:bg-error/10 transition-colors"
          >
            Delete
          </button>
        </div>
      </div>

      {/* File Info */}
      {primaryFile && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm font-medium">
              <FileText className="h-4 w-4 text-primary" />
              Source File
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-center gap-4 text-sm">
            <Badge variant="outline">{primaryFile.file_type.toUpperCase()}</Badge>
            <span className="text-secondary">
              {primaryFile.file_size ? `${(primaryFile.file_size / 1024).toFixed(1)} KB` : "Unknown size"}
            </span>
            <span className="text-secondary">
              Uploaded {new Date(primaryFile.created_at).toLocaleDateString()}
            </span>
          </CardContent>
        </Card>
      )}

      {/* Tabs */}
      <Tabs
        tabs={[
          { id: "overview", label: "Overview", icon: <FileText className="h-4 w-4" /> },
          { id: "health", label: "Health & ATS", icon: <CheckCircle2 className="h-4 w-4" /> },
          { id: "versions", label: "Version History", icon: <Calendar className="h-4 w-4" /> },
        ]}
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />

      {activeTab === "overview" && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between py-4">
            <CardTitle className="text-sm font-medium">Resume Content</CardTitle>
            {!isEditing ? (
              <button
                onClick={handleEdit}
                className="flex items-center gap-2 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-secondary hover:text-foreground hover:bg-muted/50 transition-colors"
              >
                <Edit3 className="h-3.5 w-3.5" />
                Edit Markdown
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsEditing(false)}
                  disabled={updateMutation.isPending}
                  className="flex items-center gap-2 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-secondary hover:text-foreground hover:bg-muted/50 transition-colors"
                >
                  <X className="h-3.5 w-3.5" />
                  Cancel
                </button>
                <button
                  onClick={() => updateMutation.mutate(editContent)}
                  disabled={updateMutation.isPending}
                  className="flex items-center gap-2 rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
                >
                  <Save className="h-3.5 w-3.5" />
                  {updateMutation.isPending ? "Saving..." : "Save"}
                </button>
              </div>
            )}
          </CardHeader>
          <CardContent className="p-6 pt-0">
            {isEditing ? (
              <textarea
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                className="min-h-[500px] w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary font-mono"
                placeholder="Write your resume content in Markdown here..."
              />
            ) : resume.content_markdown ? (
              <div className="prose prose-sm max-w-none text-foreground whitespace-pre-wrap leading-relaxed font-mono">
                {resume.content_markdown}
              </div>
            ) : (
              <div className="flex items-center justify-center h-48 text-sm text-secondary">
                No content available. Upload a file or click Edit to add content.
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === "health" && (
        <AtsHealthTab 
          resumeId={resumeId} 
          versionId={resume.base_version_id || resume.versions?.[0]?.id} 
        />
      )}

      {activeTab === "versions" && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Version History</CardTitle>
          </CardHeader>
          <CardContent>
            <VersionHistory resumeId={resumeId} />
          </CardContent>
        </Card>
      )}

      {showTailorModal && (
        <TailorResumeModal
          resumeId={resumeId}
          onClose={() => setShowTailorModal(false)}
          onSuccess={() => setShowTailorModal(false)}
        />
      )}
    </div>
  );
}
