"use client";

import { cn } from "@/lib/utils";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import React from "react";

export interface Application {
  id: string;
  job_title: string;
  company: string;
  status: string;
  applied_at?: string;
  ats_score?: number;
}

interface KanbanCardProps {
  application: Application;
  onClick?: () => void;
}

export function KanbanCard({ application, onClick }: KanbanCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: application.id,
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...attributes}
      {...listeners}
      onClick={onClick}
      className={cn(
        "rounded-lg border border-border bg-card p-3 cursor-grab active:cursor-grabbing transition-shadow hover:shadow-sm",
        isDragging && "shadow-lg"
      )}
    >
      <p className="text-sm font-medium text-foreground truncate">{application.job_title}</p>
      <p className="text-xs text-secondary mt-0.5">{application.company}</p>
      {application.ats_score && (
        <div className="mt-2 flex items-center gap-1.5">
          <span className="text-xs text-secondary">ATS:</span>
          <span
            className={cn(
              "text-xs font-medium",
              application.ats_score >= 80 ? "text-success" : application.ats_score >= 50 ? "text-warning" : "text-error"
            )}
          >
            {application.ats_score}
          </span>
        </div>
      )}
    </div>
  );
}
