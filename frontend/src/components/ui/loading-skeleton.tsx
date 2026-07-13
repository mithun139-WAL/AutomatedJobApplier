import { cn } from "@/lib/utils";
import React from "react";

type SkeletonVariant = "text" | "card" | "circle" | "table-row";

interface SkeletonProps {
  variant?: SkeletonVariant;
  className?: string;
  lines?: number;
}

function SkeletonLine({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded bg-muted/20", className)} />;
}

export function LoadingSkeleton({ variant = "text", className, lines = 4 }: SkeletonProps) {
  if (variant === "card") {
    return (
      <div className={cn("rounded-lg border border-border bg-card p-4 space-y-3", className)}>
        <SkeletonLine className="h-4 w-3/4" />
        <SkeletonLine className="h-3 w-1/2" />
        <SkeletonLine className="h-3 w-2/3" />
        <SkeletonLine className="h-10 w-full mt-4" />
      </div>
    );
  }

  if (variant === "circle") {
    return (
      <div className={cn("flex items-center gap-3", className)}>
        <SkeletonLine className="h-10 w-10 rounded-full" />
        <div className="space-y-2 flex-1">
          <SkeletonLine className="h-3 w-1/3" />
          <SkeletonLine className="h-3 w-1/2" />
        </div>
      </div>
    );
  }

  if (variant === "table-row") {
    return (
      <div className={cn("flex gap-4 py-3", className)}>
        <SkeletonLine className="h-4 flex-1" />
        <SkeletonLine className="h-4 w-32" />
        <SkeletonLine className="h-4 w-24" />
        <SkeletonLine className="h-4 w-20" />
      </div>
    );
  }

  // text variant
  return (
    <div className={cn("space-y-2", className)}>
      {Array.from({ length: lines }).map((_, i) => (
        <SkeletonLine key={i} className={cn("h-3", i === 0 ? "w-3/4" : "w-full")} />
      ))}
    </div>
  );
}
