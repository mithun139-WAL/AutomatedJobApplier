"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ClipboardCheck, ArrowRight } from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { EmptyState } from "@/components/ui/empty-state";
import Link from "next/link";

export default function InterviewsPage() {
  const { data: appsData, isLoading } = useQuery<any[]>({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const interviewApps = (appsData || []).filter((a: any) =>
    ["screening", "interview", "technical_round", "manager_round", "hr_round"].includes(a.status)
  );

  const stageCounts = {
    screening: interviewApps.filter((a: any) => a.status === "screening").length,
    active: interviewApps.filter((a: any) => a.status !== "screening").length,
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Interviews</h1>
        <p className="text-sm text-secondary mt-1">Track and prepare for upcoming interviews</p>
      </div>

      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "Active Interviews", value: stageCounts.active, variant: "default" as const },
          { label: "Screening Calls", value: stageCounts.screening, variant: "warning" as const },
          { label: "Total Pipeline", value: interviewApps.length, variant: "secondary" as const },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-6">
              <p className="text-sm text-secondary">{stat.label}</p>
              <p className="text-3xl font-bold text-foreground mt-1">{stat.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {isLoading ? (
        <LoadingSkeleton variant="card" lines={6} />
      ) : interviewApps.length === 0 ? (
        <Card>
          <EmptyState
            icon={ClipboardCheck}
            title="No active interviews"
            description="Move applications through the pipeline to track interviews here"
          />
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Interview Pipeline</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <ul className="divide-y divide-border">
              {interviewApps.map((app: any) => (
                <li key={app.id}>
                  <Link
                    href={`/applications/${app.id}`}
                    className="flex items-center justify-between px-4 py-3 hover:bg-muted/10 transition-colors group"
                  >
                    <div>
                      <p className="text-sm font-medium text-foreground">{app.job?.role_title || "Unknown Role"}</p>
                      <p className="text-xs text-secondary">{app.job?.company_name || "Unknown Company"}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant={app.status === "screening" ? "warning" : "default"}>
                        {app.status.replace(/_/g, " ")}
                      </Badge>
                      <ArrowRight className="h-4 w-4 text-secondary opacity-0 group-hover:opacity-100 transition-opacity" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
