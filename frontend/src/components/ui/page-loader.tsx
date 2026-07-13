import React from "react";
import { cn } from "@/lib/utils";

interface PageLoaderProps {
  className?: string;
  message?: string;
  size?: "sm" | "md" | "lg";
}

export function PageLoader({ className, message, size = "md" }: PageLoaderProps) {
  const sizeClasses = {
    sm: "h-4 w-4 border-2",
    md: "h-6 w-6 border-2",
    lg: "h-8 w-8 border-3",
  };

  return (
    <div className={cn("flex flex-col items-center justify-center gap-3", className)}>
      <div
        className={cn(
          "animate-spin rounded-full border-primary/20 border-t-primary",
          sizeClasses[size]
        )}
      />
      {message && (
        <p className="text-sm text-muted-foreground animate-pulse">{message}</p>
      )}
    </div>
  );
}

export function PageLoaderOverlay({ className, message }: { className?: string; message?: string }) {
  return (
    <div className={cn("flex items-center justify-center h-full w-full min-h-[40vh]", className)}>
      <PageLoader size="lg" message={message} />
    </div>
  );
}

export function InlineLoader({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2 text-sm text-muted-foreground", className)}>
      <div className="h-3 w-3 animate-spin rounded-full border-2 border-muted-foreground/30 border-t-muted-foreground" />
      <span>Loading...</span>
    </div>
  );
}

export function PageTransitionLoader() {
  return (
    <div className="fixed top-0 left-0 right-0 z-50 h-1 bg-primary/20 overflow-hidden">
      <div className="h-full w-1/3 bg-primary animate-[loader-slide_1s_ease-in-out_infinite] rounded-full" />
    </div>
  );
}
