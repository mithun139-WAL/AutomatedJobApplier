import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { X, Bot, FileText, ChevronDown, Check } from "lucide-react";
import api from "@/lib/api";

interface TailorResumeModalProps {
  resumeId: string;
  onClose: () => void;
  onSuccess: () => void;
}

interface Job {
  id: string;
  company_name: string;
  role_title: string;
}

export function TailorResumeModal({ resumeId, onClose, onSuccess }: TailorResumeModalProps) {
  const queryClient = useQueryClient();
  const [jobUrl, setJobUrl] = useState<string>("");
  const [notes, setNotes] = useState("");

  const importAndTailorMutation = useMutation({
    mutationFn: async () => {
      // 1. Import job
      const importResponse: any = await api.post("/jobs/import", { job_url: jobUrl });
      const jobId = importResponse.id;

      // 2. Tailor resume
      await api.post(`/resumes/${resumeId}/versions`, {
        job_id: jobId,
        tailoring_notes: notes || undefined,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resume", resumeId] });
      onSuccess();
    },
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-xl border border-border bg-card shadow-lg">
        <div className="flex items-center justify-between border-b border-border p-4">
          <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
            <Bot className="h-5 w-5 text-primary" />
            AI Resume Tailoring
          </h2>
          <button onClick={onClose} className="rounded-md p-1 text-secondary hover:bg-muted/50 transition-colors">
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="p-6 space-y-6">
          <div className="space-y-2">
            <label className="text-sm font-medium text-foreground">Target Job URL</label>
            <input
              type="url"
              value={jobUrl}
              onChange={(e) => setJobUrl(e.target.value)}
              placeholder="https://example.com/job/123"
              className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            />
            <p className="text-xs text-secondary mt-1">
              The AI will analyze the job description and rewrite your resume to highlight the most relevant skills.
            </p>
          </div>

          <div className="space-y-2">
            <label className="text-sm font-medium text-foreground">Additional Instructions (Optional)</label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Focus on my backend experience, or shorten the education section."
              className="min-h-[100px] w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
            />
          </div>
        </div>
        <div className="flex items-center justify-end gap-3 border-t border-border p-4">
          <button
            onClick={onClose}
            className="rounded-md px-4 py-2 text-sm font-medium text-secondary hover:text-foreground transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => importAndTailorMutation.mutate()}
            disabled={!jobUrl || importAndTailorMutation.isPending}
            className="flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
          >
            {importAndTailorMutation.isPending ? "Tailoring..." : "Generate Version"}
          </button>
        </div>
      </div>
    </div>
  );
}
