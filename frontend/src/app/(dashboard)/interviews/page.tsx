"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import Link from "next/link";

interface Interview {
  id: string;
  application_id: string;
  current_round: number;
  total_rounds: number | null;
  overall_status: string;
  notes: string | null;
  created_at: string;
  application?: { job?: { role_title: string; company_name: string } };
}

export default function InterviewsPage() {
  const { data: appsData } = useQuery<any>({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const apps = (appsData || []).filter((a: any) => a.status === "interview" || a.status === "technical_round" || a.status === "manager_round" || a.status === "hr_round" || a.status === "screening");

  return (
    <div className="flex flex-col gap-6">
      <div className="border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [INTERVIEWS_DASHBOARD]
        </h1>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Active</div>
          <div className="text-2xl font-bold text-[#39FF14]">{apps.filter((a: any) => a.status !== "screening").length}</div>
        </div>
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Screening</div>
          <div className="text-2xl font-bold text-[#39FF14]">{apps.filter((a: any) => a.status === "screening").length}</div>
        </div>
        <div className="border border-[#1b8a0a] p-3">
          <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Pipeline</div>
          <div className="text-2xl font-bold text-[#39FF14]">{apps.length}</div>
        </div>
      </div>

      {apps.length === 0 ? (
        <div className="p-8 text-center border border-[#1b8a0a]">
          <div className="text-xs text-[#1b8a0a]">No active interviews or screenings. Move applications through the pipeline to track them here.</div>
        </div>
      ) : (
        <div className="border border-[#1b8a0a] bg-black">
          <table className="w-full text-left text-xs font-mono border-collapse">
            <thead>
              <tr className="bg-[#051a02] border-b border-[#39FF14]">
                <th className="p-2">ROLE</th>
                <th className="p-2">COMPANY</th>
                <th className="p-2">STAGE</th>
                <th className="p-2">STATUS</th>
              </tr>
            </thead>
            <tbody>
              {apps.map((app: any) => (
                <tr key={app.id} className="border-b border-[#0d4405] hover:bg-[#051a02]">
                  <td className="p-2 font-bold text-white">
                    <Link href={`/applications/${app.id}`} className="hover:text-[#39FF14]">{app.job?.role_title || "N/A"}</Link>
                  </td>
                  <td className="p-2">{app.job?.company_name || "N/A"}</td>
                  <td className="p-2 text-[#39FF14] uppercase">{app.status.replace(/_/g, " ")}</td>
                  <td className="p-2">
                    <span className="border border-[#39FF14] text-[10px] px-1.5 py-0.5">{app.status === "screening" ? "SCHEDULED" : "IN PROGRESS"}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
