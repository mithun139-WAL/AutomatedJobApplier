import React from "react";
import { useQuery } from "@tanstack/react-query";
import { X, SplitSquareHorizontal } from "lucide-react";
import api from "@/lib/api";

interface VersionDiffModalProps {
  resumeId: string;
  newVersionId: string;
  onClose: () => void;
}

interface DiffResponse {
  version_id_old: string;
  version_id_new: string;
  old_content: string | null;
  new_content: string | null;
}

export function VersionDiffModal({ resumeId, newVersionId, onClose }: VersionDiffModalProps) {
  // To fetch a diff, the API is GET /resumes/versions/{old_id}/diff/{new_id}
  // But wait! We need the old_id. Since we don't know it upfront in this simplified UI,
  // we can just fetch the original master resume and the new version separately,
  // or assume old_id is the base version.
  // Actually, we can fetch the detailed version and the master resume and do a frontend diff,
  // or we can just fetch the version detail and show it if old_id isn't easily available.
  // For now, let's just fetch the new version's detail and display it side-by-side with master.

  const { data: masterResume } = useQuery<{ content_markdown: string }>({
    queryKey: ["resume", resumeId],
    queryFn: () => api.get(`/resumes/${resumeId}`),
  });

  const { data: versionDetail, isLoading } = useQuery<{ content_markdown: string }>({
    queryKey: ["resume", resumeId, "versionDetail", newVersionId],
    queryFn: () => api.get(`/resumes/versions/${newVersionId}/detail`),
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 backdrop-blur-sm p-4">
      <div className="flex h-full w-full max-w-6xl flex-col rounded-xl border border-border bg-card shadow-lg">
        <div className="flex items-center justify-between border-b border-border p-4">
          <h2 className="text-lg font-semibold text-foreground flex items-center gap-2">
            <SplitSquareHorizontal className="h-5 w-5 text-primary" />
            Compare Versions
          </h2>
          <button onClick={onClose} className="rounded-md p-1 text-secondary hover:bg-muted/50 transition-colors">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex flex-1 overflow-hidden">
          {isLoading ? (
            <div className="flex h-full w-full items-center justify-center">
              <span className="text-sm text-secondary animate-pulse">Loading comparison...</span>
            </div>
          ) : (
            <div className="grid grid-cols-2 w-full h-full divide-x divide-border">
              {/* Left Side: Original */}
              <div className="flex flex-col h-full overflow-hidden">
                <div className="bg-muted/30 px-4 py-2 border-b border-border">
                  <h3 className="text-sm font-medium text-foreground">Original Master Resume</h3>
                </div>
                <div className="flex-1 overflow-y-auto p-4 bg-background">
                  <div className="prose prose-sm max-w-none text-foreground whitespace-pre-wrap font-mono">
                    {masterResume?.content_markdown || "No original content available."}
                  </div>
                </div>
              </div>

              {/* Right Side: Tailored */}
              <div className="flex flex-col h-full overflow-hidden">
                <div className="bg-primary/5 px-4 py-2 border-b border-border">
                  <h3 className="text-sm font-medium text-primary">Tailored Version</h3>
                </div>
                <div className="flex-1 overflow-y-auto p-4 bg-background">
                  <div className="prose prose-sm max-w-none text-foreground whitespace-pre-wrap font-mono">
                    {versionDetail?.content_markdown || "No tailored content available."}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
