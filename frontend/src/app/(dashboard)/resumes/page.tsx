"use client";

import React, { useState, useRef, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { FileText, Upload, Plus, Bot, Edit3, Trash2, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { ResumeOverview, ResumeDetail } from "@/components/resumes/ResumeOverview";
import { AtsHealthTab } from "@/components/resumes/AtsHealthTab";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import { ScoreGauge } from "@/components/ui/score-gauge";
import { SkillsMatrix } from "@/components/ui/skills-matrix";
import { cn } from "@/lib/utils";

interface Resume {
  id: string;
  name: string;
  parsing_status: string;
  is_default: boolean;
  created_at: string;
  ats_score?: number;
}

export default function ResumesPage() {
  const queryClient = useQueryClient();
  const [selectedResume, setSelectedResume] = useState<Resume | null>(null);
  const [activeTab, setActiveTab] = useState("overview");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { data: resumes = [], isLoading } = useQuery({
    queryKey: ["resumes"],
    queryFn: () => api.get<Resume[]>("/resumes"),
  });

  const { data: resumeDetail, isLoading: isDetailLoading } = useQuery({
    queryKey: ["resume", selectedResume?.id],
    queryFn: () => api.get<ResumeDetail>(`/resumes/${selectedResume?.id}`),
    enabled: !!selectedResume?.id,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      return api.uploadFile<any>("/resumes/upload", formData, true);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Resume uploaded successfully!");
    },
    onError: (error) => {
      console.error("Upload failed:", error);
      toast.error(`Upload failed: ${error.message || "Unknown error"}`);
    }
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.delete(`/resumes/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      setSelectedResume(null);
      toast.success("Resume deleted successfully");
    },
    onError: (error) => {
      toast.error(`Failed to delete resume: ${error.message}`);
    }
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      uploadMutation.mutate(file);
      // Reset input so the same file can be uploaded again if needed
      e.target.value = '';
    }
  };

  return (
    <div className="flex h-full flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Resumes</h1>
          <p className="text-sm text-secondary mt-1">Manage and optimize your resumes</p>
        </div>
        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            onChange={handleFileChange}
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploadMutation.isPending}
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
          >
            <Upload className="h-4 w-4" />
            {uploadMutation.isPending ? "Uploading..." : "Upload"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 min-h-0">
        {/* Left: Resume List */}
        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="text-sm font-medium">All Resumes ({resumes.length})</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto p-0">
            {isLoading ? (
              <div className="p-4 space-y-3"><LoadingSkeleton variant="card" lines={4} /></div>
            ) : resumes.length === 0 ? (
              <EmptyState
                icon={FileText}
                title="No resumes yet"
                description="Upload a PDF or DOCX to get started"
                className="py-12"
                action={{
                  label: "Upload Resume",
                  onClick: () => fileInputRef.current?.click()
                }}
              />
            ) : (
              <ul className="divide-y divide-border">
                {resumes.map((resume) => (
                  <li key={resume.id}>
                    <button
                      onClick={() => {
                        setSelectedResume(resume);
                        setActiveTab("overview");
                      }}
                      className={cn(
                        "w-full text-left px-4 py-3 hover:bg-muted/10 transition-colors",
                        selectedResume?.id === resume.id && "bg-muted/20 border-l-2 border-l-primary"
                      )}
                    >
                      <div className="flex items-center justify-between">
                        <p className="text-sm font-medium text-foreground">{resume.name}</p>
                        {resume.is_default && <Badge variant="success">Default</Badge>}
                      </div>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge variant={resume.parsing_status === "completed" ? "success" : "warning"}>
                          {resume.parsing_status}
                        </Badge>
                        {resume.ats_score && (
                          <span className="text-xs text-secondary">ATS: {resume.ats_score}</span>
                        )}
                      </div>
                      <p className="text-xs text-secondary mt-1">
                        {new Date(resume.created_at).toLocaleDateString()}
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Right: Resume Detail */}
        <Card className="lg:col-span-2 overflow-hidden flex flex-col min-h-0">
          {selectedResume ? (
            <>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle>{selectedResume.name}</CardTitle>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => deleteMutation.mutate(selectedResume.id)}
                      className="rounded-md border border-border px-3 py-1.5 text-sm text-error hover:bg-error/10 transition-colors"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                    <button className="rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors">
                      <Edit3 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto">
                <Tabs
                  tabs={[
                    { id: "overview", label: "Overview", icon: <FileText className="h-4 w-4" /> },
                    { id: "health", label: "Health & ATS", icon: <Bot className="h-4 w-4" /> },
                    { id: "history", label: "Version History", icon: <Bot className="h-4 w-4" /> },
                  ]}
                  activeTab={activeTab}
                  onTabChange={setActiveTab}
                />

                {activeTab === "overview" && (
                  <div className="pt-4">
                    {isDetailLoading ? (
                      <div className="space-y-4">
                        <LoadingSkeleton variant="card" lines={3} />
                        <LoadingSkeleton variant="card" lines={5} />
                      </div>
                    ) : resumeDetail ? (
                      <ResumeOverview data={resumeDetail} />
                    ) : (
                      <div className="rounded-lg border border-border bg-background p-6">
                        <p className="text-sm text-secondary leading-relaxed">
                          Resume content not found or could not be loaded.
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {activeTab === "health" && selectedResume && (
                  <AtsHealthTab
                    resumeId={selectedResume.id}
                    versionId={resumeDetail?.base_version_id}
                  />
                )}

                {activeTab === "history" && (
                  <div className="pt-4">
                    <p className="text-sm text-secondary">Version history coming soon.</p>
                  </div>
                )}
              </CardContent>
            </>
          ) : (
            <div className="flex items-center justify-center h-full">
              <EmptyState
                icon={FileText}
                title="Select a resume"
                description="Choose a resume from the list to view its details"
              />
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
