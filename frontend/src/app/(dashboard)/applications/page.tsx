"use client";

import React, { useState, useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  DndContext,
  DragEndEvent,
  DragOverlay,
  DragStartEvent,
  PointerSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import api from "@/lib/api";
import { KanbanColumn } from "@/components/ui/kanban-column";
import { KanbanCard, Application } from "@/components/ui/kanban-card";
import { LoadingSkeleton } from "@/components/ui/loading-skeleton";
import { Dialog } from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";

const COLUMNS = [
  { id: "saved", title: "Saved" },
  { id: "applied", title: "Applied" },
  { id: "screening", title: "Screening" },
  { id: "interview", title: "Interview" },
  { id: "offer", title: "Offer" },
  { id: "rejected", title: "Rejected" },
];

export default function ApplicationsPage() {
  const queryClient = useQueryClient();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [selectedApp, setSelectedApp] = useState<Application | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 8 } })
  );

  const { data: appsData, isLoading } = useQuery({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      api.put(`/applications/${id}/status`, { status }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["applications"] }),
  });

  const applications: Application[] = (appsData as Application[]) || [];

  const grouped = useMemo(() => {
    const map: Record<string, Application[]> = {};
    COLUMNS.forEach((c) => (map[c.id] = []));
    applications.forEach((app) => {
      const status = app.status?.toLowerCase() || "saved";
      if (map[status]) map[status].push(app);
      else map["saved"].push(app);
    });
    return map;
  }, [applications]);

  const activeApp = activeId ? applications.find((a) => a.id === activeId) : null;

  function handleDragStart(event: DragStartEvent) {
    setActiveId(event.active.id as string);
  }

  function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    setActiveId(null);
    if (!over) return;

    const appId = active.id as string;
    const app = applications.find((a) => a.id === appId);
    if (!app) return;

    const newStatus = over.id as string;
    if (COLUMNS.some((c) => c.id === newStatus) && newStatus !== app.status) {
      updateStatus.mutate({ id: appId, status: newStatus });
    }
  }

  return (
    <div className="flex h-full flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-foreground">Applications</h1>
        <p className="text-sm text-secondary mt-1">Drag and drop to update status</p>
      </div>

      {isLoading ? (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="w-72 flex-shrink-0">
              <LoadingSkeleton variant="card" lines={6} />
            </div>
          ))}
        </div>
      ) : (
        <DndContext sensors={sensors} onDragStart={handleDragStart} onDragEnd={handleDragEnd}>
          <div className="flex gap-4 overflow-x-auto pb-4 flex-1">
            {COLUMNS.map((col) => (
              <KanbanColumn
                key={col.id}
                id={col.id}
                title={col.title}
                count={grouped[col.id]?.length || 0}
                applications={grouped[col.id] || []}
                onCardClick={setSelectedApp}
              />
            ))}
          </div>

          <DragOverlay>
            {activeApp ? <div className="w-72"><KanbanCard application={activeApp} /></div> : null}
          </DragOverlay>
        </DndContext>
      )}

      <Dialog open={!!selectedApp} onClose={() => setSelectedApp(null)} title={selectedApp?.job_title || ""}>
        {selectedApp && (
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              <Badge variant={selectedApp.status === "offer" ? "success" : selectedApp.status === "rejected" ? "error" : "default"}>
                {selectedApp.status}
              </Badge>
            </div>
            <p className="text-sm text-secondary">{selectedApp.company}</p>
            {selectedApp.ats_score && (
              <p className="text-sm">ATS Score: <span className="font-semibold">{selectedApp.ats_score}</span></p>
            )}
          </div>
        )}
      </Dialog>
    </div>
  );
}
