"use client";

import React from "react";
import { cn } from "@/lib/utils";

interface TabsProps {
  tabs: { id: string; label: string; icon?: React.ReactNode }[];
  activeTab: string;
  onTabChange: (id: string) => void;
  variant?: "line" | "pill";
  className?: string;
}

export function Tabs({ tabs, activeTab, onTabChange, variant = "line", className }: TabsProps) {
  return (
    <div className={cn("flex", variant === "line" ? "border-b border-border" : "gap-1", className)}>
      {tabs.map((tab) => (
        <button
          key={tab.id}
          onClick={() => onTabChange(tab.id)}
          className={cn(
            "flex items-center gap-2 whitespace-nowrap transition-all duration-150",
            variant === "line"
              ? cn(
                  "px-4 py-2.5 text-sm font-medium border-b-2 -mb-px",
                  activeTab === tab.id
                    ? "border-primary text-primary"
                    : "border-transparent text-secondary hover:text-foreground"
                )
              : cn(
                  "px-4 py-2 rounded-md text-sm font-medium",
                  activeTab === tab.id
                    ? "bg-primary/10 text-primary"
                    : "text-secondary hover:text-foreground hover:bg-muted/10"
                )
          )}
        >
          {tab.icon}
          {tab.label}
        </button>
      ))}
    </div>
  );
}

export function TabContent({ children, active, className }: { children: React.ReactNode; active: boolean; className?: string }) {
  if (!active) return null;
  return <div className={cn("pt-4", className)}>{children}</div>;
}
