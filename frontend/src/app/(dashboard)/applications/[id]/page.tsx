"use client";

import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import Link from "next/link";

interface ApplicationEvent {
  id: string;
  event_type: string;
  from_status: string | null;
  to_status: string | null;
  notes: string | null;
  occurred_at: string;
  created_by: string;
}

interface ApplicationDetail {
  id: string;
  job_id: string;
  resume_version_id: string | null;
  status: string;
  cover_letter: string | null;
  applied_at: string | null;
  applied_via: string | null;
  ats_score_at_apply: number | null;
  follow_up_date: string | null;
  notes: string | null;
  created_at: string;
  job?: { id: string; role_title: string; company_name: string; location?: string; description_md?: string };
  events?: ApplicationEvent[];
  interview?: any;
}

export default function ApplicationDetailPage() {
  const params = useParams();
  const appId = params.id as string;
  const queryClient = useQueryClient();

  const { data: app, isLoading } = useQuery<ApplicationDetail>({
    queryKey: ["application", appId],
    queryFn: () => api.get(`/applications/${appId}`),
    enabled: !!appId,
  });

  const { data: eventsData } = useQuery<ApplicationEvent[]>({
    queryKey: ["application-events", appId],
    queryFn: () => api.get(`/applications/${appId}/events`),
    enabled: !!appId,
  });
  const events: ApplicationEvent[] = eventsData || [];

  const updateMutation = useMutation({
    mutationFn: (updates: Record<string, any>) => api.patch(`/applications/${appId}`, updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["application", appId] }),
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.delete(`/applications/${appId}`),
    onSuccess: () => window.history.back(),
  });

  const statusLabels: Record<string, string> = {
    saved: "SAVED", ready: "READY", applied: "APPLIED", screening: "SCREENING",
    online_assessment: "ASSESSMENT", technical_round: "TECHNICAL", manager_round: "MANAGER",
    hr_round: "HR", offer: "OFFER", accepted: "ACCEPTED", rejected: "REJECTED", withdrawn: "WITHDRAWN",
  };

  if (isLoading) return <div className="p-8 text-xs text-[#39FF14]">LOADING...</div>;
  if (!app) return <div className="p-8 text-xs text-red-400">Application not found</div>;

  return (
    <div className="flex flex-col gap-6 max-w-4xl">
      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <div className="flex items-center gap-4">
          <Link href="/applications" className="text-[10px] text-[#1b8a0a] hover:text-[#39FF14]">← BACK</Link>
          <h1 className="text-xl font-bold text-[#39FF14] uppercase">
            {app.job?.role_title || "APPLICATION"}
          </h1>
        </div>
        <div className="flex gap-2">
          <span className="border border-[#39FF14] px-3 py-1 text-xs font-bold text-[#39FF14]">
            {statusLabels[app.status] || app.status.toUpperCase()}
          </span>
          <Button onClick={() => deleteMutation.mutate()}
            className="border border-red-500 text-red-400 hover:bg-[#051a02] text-[10px] px-2 py-1 cursor-pointer">
            WITHDRAW
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Job Info</div>
          <div className="space-y-1 text-xs">
            <div><span className="text-[#1b8a0a]">Company:</span> <span className="text-white">{app.job?.company_name}</span></div>
            <div><span className="text-[#1b8a0a]">Role:</span> <span className="text-white">{app.job?.role_title}</span></div>
            <div><span className="text-[#1b8a0a]">Location:</span> <span className="text-white">{app.job?.location || "N/A"}</span></div>
            <div><span className="text-[#1b8a0a]">Applied:</span> <span className="text-white">{app.applied_at ? new Date(app.applied_at).toLocaleDateString() : "Not yet"}</span></div>
            <div><span className="text-[#1b8a0a]">Via:</span> <span className="text-white">{app.applied_via || "N/A"}</span></div>
          </div>
        </div>

        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">ATS & Scores</div>
          <div className="space-y-1 text-xs">
            <div><span className="text-[#1b8a0a]">ATS Score:</span> <span className="text-[#39FF14]">{app.ats_score_at_apply ?? "N/A"}</span></div>
            <div><span className="text-[#1b8a0a]">Follow-up:</span> <span className="text-white">{app.follow_up_date ? new Date(app.follow_up_date).toLocaleDateString() : "Not set"}</span></div>
          </div>
          <div className="mt-2">
            <div className="text-[10px] text-[#1b8a0a] font-bold mb-1 uppercase">Quick Actions</div>
            <div className="flex gap-1 flex-wrap">
              {["applied", "screening", "interview", "offer", "rejected"].map((s) => (
                <Button key={s} onClick={() => updateMutation.mutate({ status: s })} disabled={s === app.status}
                  className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] text-[10px] px-1.5 py-0.5 cursor-pointer">
                  {s.toUpperCase()}
                </Button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {app.cover_letter && (
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Cover Letter</div>
          <div className="text-xs text-white whitespace-pre-wrap max-h-40 overflow-y-auto">{app.cover_letter}</div>
        </div>
      )}

      <div className="border border-[#1b8a0a] p-3">
        <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Notes</div>
        <textarea defaultValue={app.notes || ""} onBlur={(e) => updateMutation.mutate({ notes: e.target.value })}
          className="w-full bg-black border border-[#1b8a0a] text-[#39FF14] text-xs p-2 font-mono outline-none focus:border-[#39FF14] min-h-[80px]" />
      </div>

      <div className="border border-[#1b8a0a] p-3">
        <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Timeline</div>
        <div className="space-y-2">
          {(events.length === 0 && (!app.events || (app.events as any[]).length === 0)) ? (
            <div className="text-xs text-[#1b8a0a] italic">No events recorded</div>
          ) : (
            (events.length > 0 ? events : (app.events as ApplicationEvent[] || [])).map((evt: ApplicationEvent) => (
              <div key={evt.id} className="flex gap-3 border-l-2 border-[#39FF14] pl-3">
                <div className="text-[10px] text-[#1b8a0a] w-24 flex-shrink-0">
                  {new Date(evt.occurred_at).toLocaleDateString()}
                </div>
                <div className="flex-1">
                  <div className="text-[10px] font-bold text-[#39FF14] uppercase">{evt.event_type.replace(/_/g, " ")}</div>
                  <div className="text-xs text-white">
                    {evt.from_status && <span className="text-[#1b8a0a]">{evt.from_status} → </span>}
                    {evt.to_status && <span>{evt.to_status}</span>}
                    {evt.notes && <div className="text-[10px] text-[#1b8a0a] mt-0.5">{evt.notes}</div>}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
