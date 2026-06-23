import React from "react";

export default function AuthLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-screen bg-[#0b0f19] text-slate-100 font-sans overflow-hidden">
      {/* Left Pane - Premium Showcase (Hidden on mobile) */}
      <div className="hidden lg:flex lg:w-[45%] xl:w-[50%] relative bg-[#070a13] border-r border-slate-900/60 p-12 flex-col justify-between overflow-hidden">
        {/* Subtle grid pattern background */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-20" />
        
        {/* Ambient Gradient Glows */}
        <div className="absolute top-1/4 left-1/4 -translate-x-1/2 -translate-y-1/2 w-80 h-80 rounded-full bg-indigo-600/15 blur-[120px] pointer-events-none" />
        <div className="absolute bottom-1/4 right-1/4 translate-x-1/2 translate-y-1/2 w-96 h-96 rounded-full bg-violet-600/10 blur-[130px] pointer-events-none" />

        {/* Brand Header */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 shadow-[0_0_20px_rgba(99,102,241,0.3)]">
            <svg className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div>
            <span className="text-xl font-bold tracking-tight text-white bg-clip-text bg-gradient-to-r from-white via-slate-200 to-slate-400">
              Antigravity
            </span>
            <span className="ml-2 text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              Agent OS
            </span>
          </div>
        </div>

        {/* Premium Interactive Panel Showcase Mockup */}
        <div className="relative z-10 my-auto max-w-lg">
          <div className="p-6 rounded-2xl bg-slate-900/60 backdrop-blur-xl border border-slate-800/80 shadow-[0_20px_50px_rgba(0,0,0,0.4)]">
            {/* Window chrome */}
            <div className="flex items-center gap-2 mb-6 border-b border-slate-800/60 pb-4">
              <div className="h-3 w-3 rounded-full bg-rose-500/80" />
              <div className="h-3 w-3 rounded-full bg-amber-500/80" />
              <div className="h-3 w-3 rounded-full bg-emerald-500/80" />
              <span className="text-xs text-slate-500 font-mono ml-2">agent-match-loop.sh</span>
            </div>

            {/* Simulated Agent Execution log */}
            <div className="space-y-4 font-mono text-[13px]">
              <div className="flex items-start gap-2 text-slate-400">
                <span className="text-indigo-400">&gt;</span>
                <span>Initializing Automated Job Agent...</span>
              </div>
              <div className="flex items-start gap-2">
                <span className="text-indigo-400">&gt;</span>
                <span className="text-emerald-400 flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                  Agent State: ACTIVE (Monitoring feeds)
                </span>
              </div>
              <div className="p-3.5 rounded-lg bg-slate-950/80 border border-slate-800/80 space-y-2.5">
                <div className="flex justify-between text-xs text-slate-400">
                  <span>Target: Senior Product Engineer</span>
                  <span className="text-indigo-400 font-bold">96.8% Match</span>
                </div>
                <div className="h-1.5 w-full bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full w-[96.8%] bg-gradient-to-r from-indigo-500 via-violet-500 to-emerald-500 rounded-full" />
                </div>
                <div className="flex justify-between items-center text-[11px] text-slate-500">
                  <span>ATS keywords optimized (+12)</span>
                  <span className="text-slate-400">Tailoring cover letter...</span>
                </div>
              </div>
              <div className="flex items-center gap-2 text-slate-500">
                <span>[18:42:01] Submitting application to Stripe...</span>
                <span className="text-emerald-400">Done</span>
              </div>
            </div>
          </div>

          <div className="mt-8 space-y-3">
            <h2 className="text-2xl font-bold tracking-tight text-white">
              Stop job hunting manually.
            </h2>
            <p className="text-slate-400 leading-relaxed text-sm">
              Antigravity runs an automated, self-correcting cycle. It matches job posts, scans profiles, optimizes resumes against ATS models, and tracks application pipelines.
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="relative z-10 text-xs text-slate-600 flex justify-between">
          <span>&copy; 2026 Antigravity Inc.</span>
          <span className="hover:text-slate-400 transition-colors cursor-pointer">Security & Privacy Protocol</span>
        </div>
      </div>

      {/* Right Pane - Form Content */}
      <div className="w-full lg:w-[55%] xl:w-[50%] flex items-center justify-center p-6 sm:p-12 md:p-16 relative">
        {/* Subtle grid pattern background for mobile / form pane */}
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#131a2c_1px,transparent_1px),linear-gradient(to_bottom,#131a2c_1px,transparent_1px)] bg-[size:3rem_3rem] opacity-30 pointer-events-none lg:hidden" />
        
        {/* Glowing aura for form container */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-72 h-72 rounded-full bg-indigo-500/5 blur-[100px] pointer-events-none" />

        <div className="w-full max-w-[420px] relative z-10">
          {children}
        </div>
      </div>
    </div>
  );
}
