"use client";

import React, { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  Brain,
  TrendingUp,
  Lightbulb,
  AlertTriangle,
  RefreshCw,
  BarChart3,
  PieChart as PieChartIcon,
} from "lucide-react";
import api from "@/lib/api";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { Tabs, TabContent } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";

const COLORS = ["hsl(var(--primary))", "hsl(var(--success))", "hsl(var(--warning))", "hsl(var(--error))", "hsl(var(--secondary))"];

export default function AnalyticsPage() {
  const [activeTab, setActiveTab] = useState("overview");
  const [showAI, setShowAI] = useState(false);

  const { data: appsData, isLoading } = useQuery<any>({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const { data: funnelData } = useQuery<any>({
    queryKey: ["funnel"],
    queryFn: () => api.get("/applications/stats/funnel"),
  });

  const aiMutation = useMutation({
    mutationFn: () => api.post("/ai/agents/analytics", { period: "overall" }),
  });

  const apps: any[] = appsData || [];
  const funnel: Record<string, number> = funnelData || {};
  const aiData = aiMutation.data as any;

  const totalApps = apps.length;
  const activeApps = apps.filter((a: any) => !["rejected", "withdrawn", "accepted"].includes(a.status)).length;
  const interviewsCount = apps.filter((a: any) =>
    ["screening", "technical_round", "manager_round", "hr_round"].includes(a.status)
  ).length;
  const offersCount = apps.filter((a: any) => a.status === "offer").length;

  const statusOrder = [
    "saved", "applied", "screening", "interview",
    "online_assessment", "technical_round", "manager_round", "hr_round",
    "offer", "accepted", "rejected", "withdrawn",
  ];

  const funnelChartData = statusOrder
    .filter((s) => (funnel[s] || 0) > 0)
    .map((s) => ({
      name: s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
      count: funnel[s] || 0,
    }));

  const pieData = Object.entries(funnel)
    .filter(([_, count]) => (count as number) > 0)
    .map(([status, count]) => ({
      name: status.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
      value: count as number,
    }));

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-foreground">Analytics</h1>
          <p className="text-sm text-secondary mt-1">Track your job search performance</p>
        </div>
        <button
          onClick={() => {
            setShowAI(!showAI);
            if (!showAI && !aiData) aiMutation.mutate();
          }}
          className={cn(
            "inline-flex items-center gap-2 rounded-md border px-4 py-2 text-sm font-medium transition-colors",
            showAI
              ? "border-primary bg-primary/10 text-primary"
              : "border-border bg-background text-foreground hover:bg-muted/10"
          )}
        >
          <Brain className="h-4 w-4" />
          AI Insights
        </button>
      </div>

      {/* AI Insights Panel */}
      {showAI && (
        <Card className={cn("border-primary/30", aiMutation.isPending && "animate-pulse")}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-sm font-medium">
                <Brain className="h-4 w-4 text-primary" />
                AI-Powered Analytics
              </CardTitle>
              <button
                onClick={() => aiMutation.mutate()}
                disabled={aiMutation.isPending}
                className="text-xs text-secondary hover:text-foreground transition-colors"
              >
                <RefreshCw className={cn("h-3 w-3", aiMutation.isPending && "animate-spin")} />
              </button>
            </div>
          </CardHeader>
          <CardContent>
            {aiMutation.isPending ? (
              <LoadingSkeleton lines={5} />
            ) : aiMutation.isError ? (
              <div className="rounded-md border border-error/30 bg-error/10 p-4">
                <p className="text-sm text-error">Failed to generate insights. Please try again.</p>
              </div>
            ) : aiData ? (
              <div className="space-y-6">
                <div className="rounded-lg border border-border bg-background p-4">
                  <h4 className="text-sm font-medium text-foreground mb-2 flex items-center gap-2">
                    <BarChart3 className="h-4 w-4 text-primary" />
                    Executive Summary
                  </h4>
                  <p className="text-sm text-secondary leading-relaxed">{aiData.summary}</p>
                </div>

                {aiData.key_insights?.length > 0 && (
                  <div>
                    <h4 className="text-sm font-medium text-foreground mb-3 flex items-center gap-2">
                      <TrendingUp className="h-4 w-4 text-success" />
                      Key Insights
                    </h4>
                    <div className="space-y-2">
                      {aiData.key_insights.map((insight: any, i: number) => (
                        <div key={i} className="flex items-start gap-3 rounded-lg border border-border bg-background p-3">
                          <div
                            className={cn(
                              "mt-0.5 h-2 w-2 rounded-full flex-shrink-0",
                              insight.impact === "high"
                                ? "bg-success"
                                : insight.impact === "medium"
                                ? "bg-warning"
                                : "bg-secondary"
                            )}
                          />
                          <div>
                            <p className="text-sm text-foreground">{insight.insight}</p>
                            <p className="text-xs text-secondary mt-0.5">
                              Impact: {insight.impact} · Confidence: {Math.round((insight.confidence || 0) * 100)}%
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {aiData.recommendations?.length > 0 && (
                  <div>
                    <h4 className="text-sm font-medium text-foreground mb-3 flex items-center gap-2">
                      <Lightbulb className="h-4 w-4 text-warning" />
                      Recommendations
                    </h4>
                    <div className="space-y-2">
                      {aiData.recommendations.map((rec: any, i: number) => (
                        <div key={i} className="rounded-lg border border-border bg-background p-3">
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-sm font-medium text-foreground">{rec.action}</span>
                            <Badge
                              variant={
                                rec.priority === "high"
                                  ? "error"
                                  : rec.priority === "medium"
                                  ? "warning"
                                  : "secondary"
                              }
                            >
                              {rec.priority}
                            </Badge>
                          </div>
                          <p className="text-xs text-secondary">{rec.expected_impact}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : null}
          </CardContent>
        </Card>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: "Total Applications", value: totalApps },
          { label: "Active", value: activeApps },
          { label: "Interviews", value: interviewsCount },
          { label: "Offers", value: offersCount },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-6">
              <p className="text-sm text-secondary">{stat.label}</p>
              <p className="text-3xl font-bold text-foreground mt-1">{stat.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-primary" />
              Pipeline Distribution
            </CardTitle>
          </CardHeader>
          <CardContent>
            {funnelChartData.length === 0 ? (
              <div className="flex items-center justify-center h-48 text-sm text-secondary">No data yet</div>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={funnelChartData}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} className="text-secondary" />
                  <YAxis className="text-secondary" />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "hsl(var(--card))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <PieChartIcon className="h-4 w-4 text-primary" />
              Status Breakdown
            </CardTitle>
          </CardHeader>
          <CardContent>
            {pieData.length === 0 ? (
              <div className="flex items-center justify-center h-48 text-sm text-secondary">No data yet</div>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    outerRadius={100}
                    dataKey="value"
                    label={({ name, percent }: any) => `${name || ""} ${((percent || 0) * 100).toFixed(0)}%`}
                  >
                    {pieData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "hsl(var(--card))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
