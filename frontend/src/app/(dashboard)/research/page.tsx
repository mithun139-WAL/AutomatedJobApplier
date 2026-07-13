"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Building2, Search } from "lucide-react";
import api from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";

export default function ResearchPage() {
  const [searchQuery, setSearchQuery] = useState("");

  const { data: jobs } = useQuery<any>({
    queryKey: ["jobs"],
    queryFn: () => api.get("/jobs/search?q="),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Company Research</h1>
        <p className="text-sm text-secondary mt-1">Research companies before interviews</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Quick Select</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(jobs?.items || []).slice(0, 10).map((job: any) => (
              <button
                key={job.id}
                className="w-full text-left rounded-md border border-border bg-background px-3 py-2 text-sm hover:bg-muted/10 transition-colors"
              >
                <p className="font-medium text-foreground">{job.company_name}</p>
                <p className="text-xs text-secondary">{job.role_title}</p>
              </button>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Research Results</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="rounded-lg border border-border bg-background p-6 min-h-[400px] flex items-center justify-center">
              <p className="text-sm text-secondary">Select a company to view research</p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
