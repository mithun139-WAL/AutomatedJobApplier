"use client";

import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ClipboardCheck } from "lucide-react";

export default function InterviewPrepPage() {
  return (
    <div className="flex h-full flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Interview Prep</h1>
        <p className="text-sm text-secondary mt-1">Prepare with AI-generated questions and notes</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 flex-1 min-h-0">
        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Generated Questions</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto">
            <div className="rounded-lg border border-border bg-background p-6 min-h-[400px]">
              <p className="text-sm text-secondary">
                Select a job to generate interview questions.
              </p>
            </div>
          </CardContent>
        </Card>

        <Card className="overflow-hidden flex flex-col min-h-0">
          <CardHeader>
            <CardTitle className="text-sm font-medium">Your Notes</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto">
            <textarea
              className="h-full min-h-[400px] w-full rounded-lg border border-border bg-background p-4 text-sm resize-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              placeholder="Write your preparation notes here..."
            />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
