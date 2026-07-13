"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileText, Copy, Download } from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";

export default function CoverLettersPage() {
  const [selectedJob, setSelectedJob] = useState("");
  const [selectedResume, setSelectedResume] = useState("");

  const { data: jobs } = useQuery<any>({
    queryKey: ["jobs"],
    queryFn: () => api.get("/jobs/search?q="),
  });

  const { data: resumes } = useQuery<any[]>({
    queryKey: ["resumes"],
    queryFn: () => api.get("/resumes"),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Cover Letters</h1>
        <p className="text-sm text-secondary mt-1">Generate AI-powered cover letters</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Select Job & Resume</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-sm font-medium text-foreground">Job</label>
              <select
                value={selectedJob}
                onChange={(e) => setSelectedJob(e.target.value)}
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="">Select a job...</option>
                {(jobs?.items || []).map((job: any) => (
                  <option key={job.id} value={job.id}>{job.role_title} — {job.company_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-sm font-medium text-foreground">Resume</label>
              <select
                value={selectedResume}
                onChange={(e) => setSelectedResume(e.target.value)}
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              >
                <option value="">Select a resume...</option>
                {(resumes || []).map((r: any) => (
                  <option key={r.id} value={r.id}>{r.name}</option>
                ))}
              </select>
            </div>
            <Button className="w-full" disabled={!selectedJob || !selectedResume}>
              Generate Cover Letter
            </Button>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Generated Cover Letter</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="rounded-lg border border-border bg-background p-6 min-h-[400px]">
              <p className="text-sm text-secondary">
                Select a job and resume, then click generate to create a tailored cover letter.
              </p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
