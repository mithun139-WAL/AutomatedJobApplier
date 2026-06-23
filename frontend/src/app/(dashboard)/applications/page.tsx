"use client";

import React, { useState, useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { DndContext, DragEndEvent, DragOverlay, DragStartEvent, PointerSensor, useSensor, useSensors } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy, useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { Button } from "@/components/ui/button";
import api from "@/lib/api";
import Link from "next/link";

interface Application {
  id: string;
  user_id: string;
  job_id: string;
  resume_version_id: string | null;
  status: string;
  applied_at: string | null;
  ats_score_at_apply: number | null;
  notes: string | null;
  created_at: string;
  job?: { id: string; role_title: string; company_name: string; location?: string };
}

const STATUSES = [
  "saved", "ready", "applied", "screening", "online_assessment",
  "technical_round", "manager_round", "hr_round", "offer", "accepted", "rejected", "withdrawn",
];

function SortableCard({ app }: { app: Application }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: app.id });
  const style = { transform: CSS.Transform.toString(transform), transition, opacity: isDragging ? 0.5 : 1 };
  return (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners}
      className="border border-[#1b8a0a] p-2 mb-2 bg-black hover:border-[#39FF14] cursor-grab active:cursor-grabbing">
      <Link href={`/applications/${app.id}`} className="block">
        <div className="text-xs font-bold text-white">{app.job?.role_title || "Unknown Role"}</div>
        <div className="text-[10px] text-[#1b8a0a]">{app.job?.company_name || "Unknown Company"}</div>
        {app.ats_score_at_apply != null && <div className="text-[10px] text-[#39FF14]">ATS: {app.ats_score_at_apply}</div>}
      </Link>
    </div>
  );
}

function KanbanColumn({ status, apps }: { status: string; apps: Application[] }) {
  const { setNodeRef } = useSortable({ id: status });
  const label = status.replace(/_/g, " ").toUpperCase();
  return (
    <div ref={setNodeRef} className="flex-shrink-0 w-56 border border-[#1b8a0a] bg-black flex flex-col">
      <div className="text-[10px] font-bold text-[#39FF14] p-2 border-b border-[#1b8a0a] uppercase bg-[#051a02]">
        {label} <span className="text-[#1b8a0a]">({apps.length})</span>
      </div>
      <div className="flex-1 p-2 overflow-y-auto min-h-[200px]">
        <SortableContext items={apps.map((a) => a.id)} strategy={verticalListSortingStrategy}>
          {apps.map((app) => <SortableCard key={app.id} app={app} />)}
        </SortableContext>
      </div>
    </div>
  );
}

export default function ApplicationsPage() {
  const queryClient = useQueryClient();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } })
  );

  const { data: appsData, isLoading } = useQuery<any>({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const updateStatusMutation = useMutation({
    mutationFn: ({ id, status, reason }: { id: string; status: string; reason?: string }) =>
      api.put(`/applications/${id}/status`, { status, reason }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["applications"] }),
  });

  const apps: Application[] = appsData || [];

  const grouped = useMemo(() => {
    const map: Record<string, Application[]> = {};
    STATUSES.forEach((s) => { map[s] = []; });
    apps.forEach((app) => {
      if (map[app.status]) map[app.status].push(app);
      else map.saved.push(app);
    });
    return map;
  }, [apps]);

  function handleDragStart(event: DragStartEvent) {
    setActiveId(event.active.id as string);
  }

  function handleDragEnd(event: DragEndEvent) {
    const { active, over } = event;
    setActiveId(null);
    if (!over) return;

    const appId = active.id as string;
    const app = apps.find((a) => a.id === appId);
    if (!app) return;

    let newStatus = over.id as string;
    if (STATUSES.includes(newStatus) && newStatus !== app.status) {
      updateStatusMutation.mutate({ id: appId, status: newStatus });
    }
  }

  const activeApp = activeId ? apps.find((a) => a.id === activeId) : null;

  return (
    <div className="flex flex-col gap-4 h-[calc(100vh-100px)]">
      <div className="flex items-center justify-between border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [APPLICATION_PIPELINE]
        </h1>
        <Button onClick={() => setShowCreate(!showCreate)}
          className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#051a02] font-mono text-xs px-3 py-1 cursor-pointer">
          {showCreate ? "CLOSE" : "NEW APPLICATION"}
        </Button>
      </div>

      {isLoading ? (
        <div className="p-8 text-center text-xs text-[#39FF14] font-mono">LOADING PIPELINE...</div>
      ) : (
        <DndContext sensors={sensors} onDragStart={handleDragStart} onDragEnd={handleDragEnd}>
          <div className="flex gap-3 overflow-x-auto pb-4 flex-1">
            {STATUSES.map((status) => (
              <KanbanColumn key={status} status={status} apps={grouped[status] || []} />
            ))}
          </div>
          <DragOverlay>
            {activeApp ? (
              <div className="border border-[#39FF14] p-2 bg-black w-56 opacity-80">
                <div className="text-xs font-bold text-white">{activeApp.job?.role_title}</div>
                <div className="text-[10px] text-[#1b8a0a]">{activeApp.job?.company_name}</div>
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      )}
    </div>
  );
}
