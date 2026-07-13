"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search, ExternalLink, BarChart3, ChevronRight } from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { SkillsMatrix } from "@/components/ui/skills-matrix";
import { ScoreGauge } from "@/components/ui/score-gauge";
import { Dialog, DialogFooter } from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

interface Job {
  id: string;
  role_title: string;
  company_name: string;
  location: string | null;
  source_url: string;
  description_md: string | null;
  created_at: string;
}

export default function JobsPage() {
  const queryClient = useQueryClient();
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [newJob, setNewJob] = useState({ role_title: "", company_name: "", location: "", source_url: "" });

  const { data: jobsData, isLoading } = useQuery<any>({
    queryKey: ["jobs", searchQuery],
    queryFn: () => api.get<any>(`/jobs/search?q=${searchQuery}`),
  });

  const createJob = useMutation({
    mutationFn: (payload: any) => api.post("/jobs", payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setShowAddDialog(false);
      setNewJob({ role_title: "", company_name: "", location: "", source_url: "" });
    },
  });

  const scrapeJobs = useMutation({
    mutationFn: () => api.post("/jobs/scrape"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
    },
  });

  const jobs: Job[] = jobsData?.items || [];
  const filteredJobs = jobs.filter(
    (j) =>
      j.role_title?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      j.company_name?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="flex h-full flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Jobs</h1>
          <p className="text-sm text-secondary mt-1">Track and analyze job opportunities</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => scrapeJobs.mutate()}
            disabled={scrapeJobs.isPending}
            className="rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-muted/10 disabled:opacity-50 transition-colors"
          >
            {scrapeJobs.isPending ? "Fetching..." : "Fetch Latest Jobs"}
          </button>
          <button
            onClick={() => setShowAddDialog(true)}
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            Add Job
          </button>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary" />
        <input
          type="text"
          placeholder="Search jobs by title or company..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="flex h-10 w-full rounded-md border border-input bg-background pl-10 pr-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        />
      </div>

      {/* Three-panel layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 flex-1 min-h-0">
        {/* Left: Job List */}
        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="text-sm font-medium">All Jobs ({filteredJobs.length})</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto p-0">
            {isLoading ? (
              <div className="p-4 space-y-3"><LoadingSkeleton variant="card" lines={5} /></div>
            ) : filteredJobs.length === 0 ? (
              <div className="p-8 text-center text-sm text-secondary">No jobs found</div>
            ) : (
              <ul className="divide-y divide-border">
                {filteredJobs.map((job) => (
                  <li key={job.id}>
                    <button
                      onClick={() => setSelectedJob(job)}
                      className={cn(
                        "w-full text-left px-4 py-3 hover:bg-muted/10 transition-colors",
                        selectedJob?.id === job.id && "bg-muted/20 border-l-2 border-l-primary"
                      )}
                    >
                      <p className="text-sm font-medium text-foreground">{job.role_title}</p>
                      <p className="text-xs text-secondary mt-0.5">{job.company_name} · {job.location || "Remote"}</p>
                      <p className="text-xs text-secondary mt-1">
                        Added {new Date(job.created_at).toLocaleDateString()}
                      </p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Middle: Job Detail */}
        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Details</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto">
            {selectedJob ? (
              <div className="space-y-4">
                <div>
                  <h3 className="text-lg font-semibold text-foreground">{selectedJob.role_title}</h3>
                  <p className="text-sm text-secondary">{selectedJob.company_name}</p>
                  {selectedJob.location && (
                    <Badge variant="outline" className="mt-1">{selectedJob.location}</Badge>
                  )}
                </div>

                {selectedJob.source_url && (
                  <a
                    href={selectedJob.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-sm text-primary hover:underline"
                  >
                    <ExternalLink className="h-3 w-3" />
                    View Original Posting
                  </a>
                )}

                <div>
                  <h4 className="text-sm font-medium text-foreground mb-2">Description</h4>
                  <div 
                    className="text-sm text-secondary whitespace-pre-wrap leading-relaxed [&>a]:text-primary [&>a]:underline"
                    dangerouslySetInnerHTML={{ 
                      __html: (selectedJob.description_md || "No description available.")
                        .replace(/\[(.*?)\]\((.*?)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
                    }}
                  />
                </div>
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-sm text-secondary">
                Select a job to view details
              </div>
            )}
          </CardContent>
        </Card>

        {/* Right: Match Analysis */}
        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-sm font-medium">
              <BarChart3 className="h-4 w-4 text-primary" />
              Match Analysis
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto">
            {selectedJob ? (
              <div className="flex flex-col items-center justify-center h-full text-center p-6 text-sm text-secondary">
                <BarChart3 className="h-12 w-12 text-muted-foreground mb-4" />
                <p className="font-medium text-foreground">No Match Analysis Yet</p>
                <p className="mt-1">Run an AI match analysis with your master resume to see your score, missing skills, and a breakdown.</p>
                <Button variant="outline" className="mt-4" disabled>Run Analysis (Coming Soon)</Button>
              </div>
            ) : (
              <div className="flex items-center justify-center h-full text-sm text-secondary">
                Select a job to see match analysis
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Add Job Dialog */}
      <Dialog
        open={showAddDialog}
        onClose={() => setShowAddDialog(false)}
        title="Add Job"
        description="Enter the job details manually"
      >
        <div className="space-y-4">
          <div>
            <label className="text-sm font-medium text-foreground">Role Title *</label>
            <input
              type="text"
              value={newJob.role_title}
              onChange={(e) => setNewJob({ ...newJob, role_title: e.target.value })}
              className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              placeholder="e.g. Senior Frontend Engineer"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground">Company *</label>
            <input
              type="text"
              value={newJob.company_name}
              onChange={(e) => setNewJob({ ...newJob, company_name: e.target.value })}
              className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              placeholder="e.g. Acme Corp"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground">Location</label>
            <input
              type="text"
              value={newJob.location}
              onChange={(e) => setNewJob({ ...newJob, location: e.target.value })}
              className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              placeholder="e.g. San Francisco, CA"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground">Source URL</label>
            <input
              type="text"
              value={newJob.source_url}
              onChange={(e) => setNewJob({ ...newJob, source_url: e.target.value })}
              className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              placeholder="https://..."
            />
          </div>
        </div>
        <DialogFooter>
          <button
            onClick={() => setShowAddDialog(false)}
            className="rounded-md border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-muted/10 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => createJob.mutate(newJob)}
            disabled={!newJob.role_title || !newJob.company_name || createJob.isPending}
            className="rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
          >
            {createJob.isPending ? "Saving..." : "Save Job"}
          </button>
        </DialogFooter>
      </Dialog>
    </div>
  );
}
