"use client";

import { cn } from "@/lib/utils";
import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import React from "react";
import { Application, KanbanCard } from "./kanban-card";
import { EmptyState } from "./empty-state";

interface KanbanColumnProps {
  id: string;
  title: string;
  count: number;
  applications: Application[];
  onCardClick?: (app: Application) => void;
  className?: string;
}

const statusColors: Record<string, string> = {
  saved: "border-l-blue-500",
  applied: "border-l-yellow-500",
  screening: "border-l-orange-500",
  interview: "border-l-purple-500",
  offer: "border-l-success",
  rejected: "border-l-error",
};

export function KanbanColumn({ id, title, count, applications, onCardClick, className }: KanbanColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id });

  return (
    <div
      className={cn(
        "flex w-72 flex-shrink-0 flex-col rounded-lg border border-border bg-card/50",
        isOver && "bg-card/80 ring-1 ring-primary/30",
        className
      )}
    >
      <div className={cn("flex items-center justify-between border-b border-border px-4 py-3 border-l-2", statusColors[id] || "border-l-border")}>
        <h3 className="text-sm font-semibold text-foreground">{title}</h3>
        <span className="rounded-full bg-muted/20 px-2 py-0.5 text-xs font-medium text-secondary">{count}</span>
      </div>

      <div ref={setNodeRef} className="flex-1 space-y-2 overflow-y-auto p-3 min-h-[200px]">
        <SortableContext items={applications.map((a) => a.id)} strategy={verticalListSortingStrategy}>
          {applications.length > 0 ? (
            applications.map((app) => (
              <KanbanCard key={app.id} application={app} onClick={() => onCardClick?.(app)} />
            ))
          ) : (
            <EmptyState
              title="Empty"
              description="Drag items here"
              className="py-8"
            />
          )}
        </SortableContext>
      </div>
    </div>
  );
}
