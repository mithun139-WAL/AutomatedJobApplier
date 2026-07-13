"use client";

import { cn } from "@/lib/utils";
import { CheckCircle2, XCircle } from "lucide-react";
import React from "react";

interface SkillsMatrixProps {
  matched: string[];
  missing: string[];
  className?: string;
}

export function SkillsMatrix({ matched, missing, className }: SkillsMatrixProps) {
  return (
    <div className={cn("grid grid-cols-1 sm:grid-cols-2 gap-4", className)}>
      <div>
        <h4 className="text-sm font-medium text-success mb-2 flex items-center gap-1.5">
          <CheckCircle2 className="h-4 w-4" />
          Matched ({matched.length})
        </h4>
        <div className="flex flex-wrap gap-1.5">
          {matched.length > 0
            ? matched.map((skill, i) => (
                <span
                  key={i}
                  className="inline-flex items-center rounded-full bg-success/10 px-2.5 py-1 text-xs font-medium text-success border border-success/20"
                >
                  {skill}
                </span>
              ))
            : <span className="text-xs text-secondary">None</span>}
        </div>
      </div>
      <div>
        <h4 className="text-sm font-medium text-error mb-2 flex items-center gap-1.5">
          <XCircle className="h-4 w-4" />
          Missing ({missing.length})
        </h4>
        <div className="flex flex-wrap gap-1.5">
          {missing.length > 0
            ? missing.map((skill, i) => (
                <span
                  key={i}
                  className="inline-flex items-center rounded-full bg-error/10 px-2.5 py-1 text-xs font-medium text-error border border-error/20"
                >
                  {skill}
                </span>
              ))
            : <span className="text-xs text-secondary">None</span>}
        </div>
      </div>
    </div>
  );
}
