import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, GitCommit, SplitSquareHorizontal } from "lucide-react";
import api from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { VersionDiffModal } from "./VersionDiffModal";

interface VersionHistoryProps {
  resumeId: string;
}

interface ResumeVersion {
  id: string;
  version_number: number;
  status: string;
  is_approved: boolean;
  ats_score: number | null;
  created_at: string;
  job_id?: string;
  job?: { company_name: string; role_title: string };
}

export function VersionHistory({ resumeId }: VersionHistoryProps) {
  const queryClient = useQueryClient();
  const [diffVersionId, setDiffVersionId] = useState<string | null>(null);

  const { data, isLoading } = useQuery<{ items: ResumeVersion[] }>({
    queryKey: ["resume", resumeId, "versions"],
    queryFn: () => api.get(`/resumes/${resumeId}/versions`),
  });

  const approveMutation = useMutation({
    mutationFn: (versionId: string) => api.post(`/resumes/versions/${versionId}/approve`, {}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resume", resumeId] });
      queryClient.invalidateQueries({ queryKey: ["resume", resumeId, "versions"] });
    },
  });

  const versions = data?.items || [];

  if (isLoading) {
    return <div className="text-sm text-secondary animate-pulse">Loading versions...</div>;
  }

  if (versions.length === 0) {
    return <p className="text-sm text-secondary">No AI-tailored versions have been generated yet.</p>;
  }

  return (
    <div className="space-y-4">
      <ul className="divide-y divide-border rounded-md border border-border">
        {versions.map((v) => (
          <li key={v.id} className="p-4 hover:bg-muted/10 transition-colors">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10 text-primary">
                  <GitCommit className="h-5 w-5" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h4 className="text-sm font-medium text-foreground">Version {v.version_number}</h4>
                    {v.is_approved && <Badge variant="success">Approved</Badge>}
                    <Badge variant={v.status === "completed" ? "success" : v.status === "pending" ? "warning" : "secondary"}>
                      {v.status}
                    </Badge>
                  </div>
                  <div className="mt-1 flex items-center gap-4 text-xs text-secondary">
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      {new Date(v.created_at).toLocaleString()}
                    </span>
                    {v.job_id && (
                      <span className="flex items-center gap-1 font-medium text-primary/80">
                        Target Job ID: {v.job_id.substring(0, 8)}
                      </span>
                    )}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3">
                {v.ats_score != null && (
                  <div className="text-right mr-4">
                    <div className="text-xs text-secondary">ATS Score</div>
                    <div className="text-lg font-bold text-primary">{v.ats_score}</div>
                  </div>
                )}
                <button
                  onClick={() => setDiffVersionId(v.id)}
                  className="flex items-center gap-1.5 rounded-md border border-border px-3 py-1.5 text-sm font-medium text-secondary hover:text-foreground hover:bg-muted/50 transition-colors"
                >
                  <SplitSquareHorizontal className="h-3.5 w-3.5" />
                  Compare
                </button>
                {!v.is_approved && v.status === "completed" && (
                  <button
                    onClick={() => approveMutation.mutate(v.id)}
                    disabled={approveMutation.isPending}
                    className="flex items-center gap-1.5 rounded-md bg-success/10 px-3 py-1.5 text-sm font-medium text-success hover:bg-success/20 disabled:opacity-50 transition-colors"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Approve
                  </button>
                )}
              </div>
            </div>
          </li>
        ))}
      </ul>

      {diffVersionId && (
        <VersionDiffModal
          resumeId={resumeId}
          newVersionId={diffVersionId}
          onClose={() => setDiffVersionId(null)}
        />
      )}
    </div>
  );
}
