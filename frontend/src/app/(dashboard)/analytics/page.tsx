"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

const COLORS = ["#39FF14", "#1b8a0a", "#0d4405", "#ff4444", "#ffaa00", "#44aaff"];

export default function AnalyticsPage() {
  const { data: appsData, isLoading } = useQuery<any>({
    queryKey: ["applications"],
    queryFn: () => api.get("/applications"),
  });

  const { data: funnelData } = useQuery<any>({
    queryKey: ["funnel"],
    queryFn: () => api.get("/applications/stats/funnel"),
  });

  const apps = appsData || [];
  const funnel = funnelData || {};

  const totalApps = apps.length;
  const activeApps = apps.filter((a: any) => !["rejected", "withdrawn", "accepted"].includes(a.status)).length;
  const interviewsCount = apps.filter((a: any) => ["screening", "technical_round", "manager_round", "hr_round"].includes(a.status)).length;
  const offersCount = apps.filter((a: any) => a.status === "offer").length;
  const acceptedCount = apps.filter((a: any) => a.status === "accepted").length;
  const rejectedCount = apps.filter((a: any) => a.status === "rejected").length;

  const pipelineData = Object.entries(funnel).map(([status, count]) => ({
    name: status.replace(/_/g, " ").toUpperCase(),
    value: count as number,
  }));

  const statusOrder = ["saved", "ready", "applied", "screening", "online_assessment", "technical_round", "manager_round", "hr_round", "offer", "accepted", "rejected", "withdrawn"];
  const funnelChartData = statusOrder
    .filter((s) => (funnel[s] || 0) > 0)
    .map((s) => ({ name: s.replace(/_/g, " ").toUpperCase(), count: funnel[s] || 0 }));

  return (
    <div className="flex flex-col gap-6">
      <div className="border-b border-[#1b8a0a] pb-4">
        <h1 className="text-2xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          [ANALYTICS_DASHBOARD]
        </h1>
      </div>

      {isLoading ? (
        <div className="p-8 text-center text-xs text-[#39FF14]">LOADING...</div>
      ) : (
        <>
          <div className="grid grid-cols-5 gap-4">
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Total Apps</div>
              <div className="text-2xl font-bold text-[#39FF14]">{totalApps}</div>
            </div>
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Active</div>
              <div className="text-2xl font-bold text-white">{activeApps}</div>
            </div>
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Interview Rate</div>
              <div className="text-2xl font-bold text-[#39FF14]">{totalApps > 0 ? Math.round((interviewsCount / totalApps) * 100) : 0}%</div>
            </div>
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Offer Rate</div>
              <div className="text-2xl font-bold text-yellow-400">{totalApps > 0 ? Math.round((offersCount / totalApps) * 100) : 0}%</div>
            </div>
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] uppercase font-bold">Success Rate</div>
              <div className="text-2xl font-bold text-green-400">{totalApps > 0 ? Math.round((acceptedCount / totalApps) * 100) : 0}%</div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Pipeline Distribution</div>
              {funnelChartData.length === 0 ? (
                <div className="text-xs text-[#1b8a0a] italic">No data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={funnelChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#0d4405" />
                    <XAxis dataKey="name" tick={{ fill: "#1b8a0a", fontSize: 10 }} />
                    <YAxis tick={{ fill: "#1b8a0a", fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: "#000", border: "1px solid #39FF14", borderRadius: 0 }} />
                    <Bar dataKey="count" fill="#39FF14" />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>

            <div className="border border-[#1b8a0a] p-3">
              <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Status Breakdown</div>
              {pipelineData.length === 0 ? (
                <div className="text-xs text-[#1b8a0a] italic">No data yet</div>
              ) : (
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie data={pipelineData} cx="50%" cy="50%" outerRadius={80} dataKey="value" label={({ name }) => name}>
                      {pipelineData.map((_: any, idx: number) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ backgroundColor: "#000", border: "1px solid #39FF14", borderRadius: 0 }} />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="border border-[#1b8a0a] p-3">
            <div className="text-[10px] text-[#1b8a0a] font-bold mb-2 uppercase">Outcomes</div>
            <div className="grid grid-cols-4 gap-4 text-xs">
              <div><span className="text-[#1b8a0a]">Offers:</span> <span className="text-yellow-400 font-bold">{offersCount}</span></div>
              <div><span className="text-[#1b8a0a]">Accepted:</span> <span className="text-green-400 font-bold">{acceptedCount}</span></div>
              <div><span className="text-[#1b8a0a]">Rejected:</span> <span className="text-red-400 font-bold">{rejectedCount}</span></div>
              <div><span className="text-[#1b8a0a]">Interviews:</span> <span className="text-[#39FF14] font-bold">{interviewsCount}</span></div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
