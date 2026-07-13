"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Calendar, TrendingUp, Briefcase, FileText } from "lucide-react";
import Link from "next/link";
import { ScoreGauge } from "@/components/ui/score-gauge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";

export default function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard"],
    queryFn: async () => {
      await new Promise((r) => setTimeout(r, 800));
      return {
        nextActions: [
          { id: "1", text: "Follow up on Senior Frontend Engineer application at Vercel", href: "/applications" },
          { id: "2", text: "Prepare for screening call with Stripe", href: "/interviews/prep" },
          { id: "3", text: "Tailor resume for Staff Product Designer at Notion", href: "/jobs" },
          { id: "4", text: "Research company: Linear for upcoming interview", href: "/research" },
        ],
        upcomingInterviews: [
          { id: "1", company: "Stripe", role: "Product Engineer", date: "Tomorrow, 10:00 AM" },
          { id: "2", company: "Linear", role: "Software Engineer", date: "Jun 28, 2:00 PM" },
        ],
        funnel: { saved: 12, applied: 8, interview: 3, offer: 1 },
        atsScore: 84,
      };
    },
  });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <LoadingSkeleton variant="card" />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2"><LoadingSkeleton variant="card" lines={6} /></div>
          <LoadingSkeleton variant="card" lines={4} />
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Dashboard</h1>
        <p className="text-sm text-secondary mt-1">Your career command center</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main column */}
        <div className="lg:col-span-2 space-y-6">
          {/* Next Actions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ArrowRight className="h-4 w-4 text-primary" />
                Next Actions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="divide-y divide-border">
                {data?.nextActions.map((action) => (
                  <li key={action.id}>
                    <Link
                      href={action.href}
                      className="flex items-center justify-between py-3 px-2 rounded-md hover:bg-muted/10 transition-colors group"
                    >
                      <span className="text-sm text-foreground group-hover:text-primary transition-colors">{action.text}</span>
                      <ArrowRight className="h-4 w-4 text-secondary opacity-0 group-hover:opacity-100 transition-opacity" />
                    </Link>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* Upcoming Interviews */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-primary" />
                Upcoming Interviews
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="divide-y divide-border">
                {data?.upcomingInterviews.map((interview) => (
                  <li key={interview.id} className="py-3 px-2">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-foreground">{interview.role}</p>
                        <p className="text-xs text-secondary">{interview.company}</p>
                      </div>
                      <div className="text-right">
                        <span className="inline-flex items-center rounded-full bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary">
                          {interview.date}
                        </span>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        </div>

        {/* Side column */}
        <div className="space-y-6">
          {/* ATS Score */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-primary" />
                Avg ATS Score
              </CardTitle>
            </CardHeader>
            <CardContent className="flex justify-center py-4">
              <ScoreGauge score={data?.atsScore || 0} label="Last 5 resumes" size="md" />
            </CardContent>
          </Card>

          {/* Application Funnel */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Briefcase className="h-4 w-4 text-primary" />
                Pipeline
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-3">
                {Object.entries(data?.funnel || {}).map(([key, value]) => (
                  <div key={key} className="rounded-lg border border-border bg-background p-3 text-center">
                    <p className="text-xl font-bold text-foreground">{value}</p>
                    <p className="text-xs text-secondary capitalize mt-0.5">{key}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Quick Actions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-primary" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <Link href="/jobs" className={cn("flex w-full items-center justify-center rounded-md border border-border bg-background px-4 py-2 text-sm font-medium hover:bg-muted/10 transition-colors")}>
                Browse Jobs
              </Link>
              <Link href="/resumes" className={cn("flex w-full items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors")}>
                Upload Resume
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
