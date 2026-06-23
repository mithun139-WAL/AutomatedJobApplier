import React from "react";
import { Home, Briefcase, User, FileText, Terminal, Mail, BarChart3, Bell } from "lucide-react";
import Link from "next/link";
import { colors } from "@/lib/colors";

const Sidebar = () => {
  return (
    <div className="w-64 p-4 bg-black border-r border-[#1b8a0a] text-[#39FF14] flex flex-col font-mono">
      <div className="mb-8 border-b border-[#1b8a0a] pb-4">
        <h2 className="text-xl font-extrabold tracking-widest text-[#39FF14] uppercase">
          CAREER_AI_OS
        </h2>
        <div className="text-[10px] text-[#1b8a0a] mt-1">V5.340 // SECURE LINE</div>
      </div>
      <nav>
        <ul>
          <li className="mb-4">
            <Link href="/jobs" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <Home className="mr-2.5 w-4 h-4" />
              <span>[1] JOBS_LIST</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/applications" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <Briefcase className="mr-2.5 w-4 h-4" />
              <span>[2] APPLICATIONS</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/interviews" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <Mail className="mr-2.5 w-4 h-4" />
              <span>[3] INTERVIEWS</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/profile" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <User className="mr-2.5 w-4 h-4" />
              <span>[4] USER_PROFILE</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/resumes" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <FileText className="mr-2.5 w-4 h-4" />
              <span>[5] RESUMES_DB</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/analytics" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <BarChart3 className="mr-2.5 w-4 h-4" />
              <span>[6] ANALYTICS</span>
            </Link>
          </li>
          <li className="mb-4">
            <Link href="/observability" className="flex items-center px-2 py-1.5 border border-transparent hover:border-[#39FF14] hover:bg-[#051a02] transition">
              <Terminal className="mr-2.5 w-4 h-4" />
              <span>[7] SYS_CONSOLE</span>
            </Link>
          </li>
        </ul>
      </nav>
      <div className="mt-auto pt-4 border-t border-[#0d4405] text-[10px] text-[#1b8a0a]">
        STATUS: ONLINE<br />
        PORT: 127.0.0.1:8000
      </div>
    </div>
  );
};

export default Sidebar;
