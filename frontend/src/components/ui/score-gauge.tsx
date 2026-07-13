"use client";

import { cn } from "@/lib/utils";
import React from "react";

interface ScoreGaugeProps {
  score: number;
  maxScore?: number;
  label: string;
  size?: "sm" | "md" | "lg";
  className?: string;
}

const sizeConfig = {
  sm: { dimension: 80, strokeWidth: 5, fontSize: 14 },
  md: { dimension: 120, strokeWidth: 8, fontSize: 24 },
  lg: { dimension: 160, strokeWidth: 10, fontSize: 32 },
};

export function ScoreGauge({ score, maxScore = 100, label, size = "md", className }: ScoreGaugeProps) {
  const { dimension, strokeWidth, fontSize } = sizeConfig[size];
  const radius = (dimension - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const adjustedScore = Math.min(Math.max(score, 0), maxScore);
  const offset = circumference - (adjustedScore / maxScore) * circumference;

  const getColor = (value: number) => {
    if (value >= 80) return "stroke-success";
    if (value >= 50) return "stroke-warning";
    return "stroke-error";
  };

  return (
    <div className={cn("flex flex-col items-center gap-2", className)}>
      <svg width={dimension} height={dimension} className="-rotate-90">
        <circle
          cx={dimension / 2}
          cy={dimension / 2}
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth={strokeWidth}
          className="text-muted/20"
        />
        <circle
          cx={dimension / 2}
          cy={dimension / 2}
          r={radius}
          fill="none"
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className={cn("transition-all duration-700", getColor(adjustedScore))}
        />
        <text
          x="50%"
          y="50%"
          textAnchor="middle"
          dominantBaseline="central"
          className="fill-foreground font-bold"
          style={{ fontSize, transform: "rotate(90deg)", transformOrigin: "center" }}
        >
          {adjustedScore}
        </text>
      </svg>
      <span className="text-xs font-medium text-secondary uppercase tracking-wider">{label}</span>
    </div>
  );
}
