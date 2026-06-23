"use client";

import { useAuth } from "@/hooks/useAuth";
import { useRouter } from "next/navigation";
import React, { ComponentType, useEffect } from "react";

export function withAuth<T extends object>(WrappedComponent: ComponentType<T>) {
  const WithAuthComponent = (props: T) => {
    const { isAuthenticated, isLoading } = useAuth();
    const router = useRouter();

    useEffect(() => {
      if (!isLoading && !isAuthenticated) {
        router.push("/sign-in");
      }
    }, [isLoading, isAuthenticated, router]);

    if (isLoading) {
      return (
        <div className="flex items-center justify-center min-h-screen bg-[#0b0f19]">
          <div className="relative flex flex-col items-center">
            {/* Ambient Background Glow */}
            <div className="absolute -inset-10 bg-indigo-500/10 blur-2xl rounded-full animate-pulse" />
            
            {/* Spinning Loader */}
            <div className="relative w-16 h-16 rounded-full border-2 border-slate-800 border-t-indigo-500 animate-spin" />
            
            <span className="mt-6 text-sm font-medium tracking-wide text-slate-400 animate-pulse">
              Syncing Core Environment...
            </span>
          </div>
        </div>
      );
    }

    if (!isAuthenticated) {
      return null;
    }

    return <WrappedComponent {...props} />;
  };

  return WithAuthComponent;
}
