"use client";

import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, Building2, Briefcase, MapPin, Calendar } from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";

interface ApplicationDetail {
  id: string;
  job_id: string;
  status: string;
  applied_at: string | null;
  ats_score_at_apply: number | null;
  notes: string | null;
  cover_letter: string | null;
  job?: { role_title: string; company_name: string; location?: string };
  events?: { id: string; event_type: string; from_status: string | null; to_status: string | null; notes: string | null; occurred_at: string }[];
}

const statusBadge: Record<string, "default" | "success" | "warning" | "error" | "secondary"> = {
  saved: "secondary",
  applied: "default",
  screening: "warning",
  interview: "default",
  offer: "success",
  accepted: "success",
  rejected: "error",
  withdrawn: "secondary",
};

export default function ApplicationDetailPage() {
  const params = useParams();
  const router = useRouter();
  const appId = params.id as string;
  const queryClient = useQueryClient();

  const { data: app, isLoading } = useQuery<ApplicationDetail>({
    queryKey: ["application", appId],
    queryFn: () => api.get(`/applications/${appId}`),
    enabled: !!appId,
  });

  const updateMutation = useMutation({
    mutationFn: (updates: Record<string, any>) => api.patch(`/applications/${appId}`, updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["application", appId] }),
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.delete(`/applications/${appId}`),
    onSuccess: () => router.back(),
  });

  if (isLoading) return <div className="p-8"><LoadingSkeleton variant="card" lines={8} /></div>;
  if (!app) return <div className="p-8 text-sm text-secondary">Application not found</div>;

  const events = app.events || [];

  return (
    <div className="max-w-4xl space-y-8">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <button onClick={() => router.back()} className="rounded-md p-1 text-secondary hover:text-foreground transition-colors">
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-semibold text-foreground">{app.job?.role_title || "Application"}</h1>
              <Badge variant={statusBadge[app.status] || "default"}>{app.status}</Badge>
            </div>
            <p className="text-sm text-secondary mt-1">{app.job?.company_name}</p>
          </div>
        </div>
        <button
          onClick={() => deleteMutation.mutate()}
          className="rounded-md border border-border px-3 py-1.5 text-sm text-error hover:bg-error/10 transition-colors"
        >
          Withdraw
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Job Info */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm font-medium">
              <Briefcase className="h-4 w-4 text-primary" />
              Job Details
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center gap-2 text-sm">
              <Building2 className="h-4 w-4 text-secondary" />
              <span className="text-foreground">{app.job?.company_name}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <MapPin className="h-4 w-4 text-secondary" />
              <span className="text-secondary">{app.job?.location || "Remote"}</span>
            </div>
            {app.applied_at && (
              <div className="flex items-center gap-2 text-sm">
                <Calendar className="h-4 w-4 text-secondary" />
                <span className="text-secondary">Applied {new Date(app.applied_at).toLocaleDateString()}</span>
              </div>
            )}
            {app.ats_score_at_apply != null && (
              <div className="mt-3 pt-3 border-t border-border">
                <span className="text-sm text-secondary">ATS Score: </span>
                <span className={`text-sm font-semibold ${app.ats_score_at_apply >= 80 ? "text-success" : app.ats_score_at_apply >= 50 ? "text-warning" : "text-error"}`}>
                  {app.ats_score_at_apply}
                </span>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quick Status */}
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Update Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-2">
              {["applied", "screening", "interview", "offer", "rejected"].map((s) => (
                <button
                  key={s}
                  onClick={() => updateMutation.mutate({ status: s })}
                  disabled={s === app.status}
                  className="rounded-md border border-border px-3 py-1.5 text-sm font-medium hover:bg-muted/10 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  {s.charAt(0).toUpperCase() + s.slice(1)}
                </button>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Notes */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">Notes</CardTitle>
        </CardHeader>
        <CardContent>
          <textarea
            defaultValue={app.notes || ""}
            onBlur={(e) => updateMutation.mutate({ notes: e.target.value })}
            className="w-full min-h-[100px] rounded-lg border border-input bg-background p-3 text-sm resize-y focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            placeholder="Add notes about this application..."
          />
        </CardContent>
      </Card>

      {/* Timeline */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">Timeline</CardTitle>
        </CardHeader>
        <CardContent>
          {events.length === 0 ? (
            <p className="text-sm text-secondary">No events recorded yet.</p>
          ) : (
            <ul className="space-y-4">
              {events.map((evt) => (
                <li key={evt.id} className="flex gap-4 border-l-2 border-primary pl-4">
                  <div className="text-xs text-secondary w-24 flex-shrink-0 pt-0.5">
                    {new Date(evt.occurred_at).toLocaleDateString()}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-foreground capitalize">{evt.event_type.replace(/_/g, " ")}</p>
                    {(evt.from_status || evt.to_status) && (
                      <p className="text-xs text-secondary mt-0.5">
                        {evt.from_status && <span className="text-secondary">{evt.from_status} → </span>}
                        {evt.to_status && <span className="text-foreground font-medium">{evt.to_status}</span>}
                      </p>
                    )}
                    {evt.notes && <p className="text-xs text-secondary mt-1">{evt.notes}</p>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {/* Cover Letter */}
      {app.cover_letter && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Cover Letter</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="rounded-lg border border-border bg-background p-4 text-sm text-secondary whitespace-pre-wrap leading-relaxed max-h-60 overflow-y-auto">
              {app.cover_letter}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
