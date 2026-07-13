"use client";

import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Activity } from "lucide-react";

export default function ObservabilityPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Observability</h1>
        <p className="text-sm text-secondary mt-1">System monitoring and logs</p>
      </div>

      <div className="grid grid-cols-3 gap-4">
        {[
          { label: "API Requests", value: "1,234" },
          { label: "Error Rate", value: "0.02%" },
          { label: "Avg Response", value: "145ms" },
        ].map((stat) => (
          <Card key={stat.label}>
            <CardContent className="p-6">
              <p className="text-sm text-secondary">{stat.label}</p>
              <p className="text-2xl font-bold text-foreground mt-1">{stat.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-sm font-medium">
            <Activity className="h-4 w-4 text-primary" />
            System Logs
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-border bg-background p-4">
            <pre className="text-xs text-secondary font-mono">No log data available.</pre>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
