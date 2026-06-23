"use client";

import React from "react";
import { useAuth } from "@/hooks/useAuth";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";

const Header = () => {
  const { logout } = useAuth();
  const router = useRouter();

  const handleLogout = () => {
    logout();
    router.push("/sign-in");
  };

  return (
    <header className="bg-black border-b border-[#1b8a0a] flex items-center justify-between p-4 shrink-0">
      <div>
        <h1 className="text-xl font-bold tracking-widest text-[#39FF14] uppercase">SYS_CONSOLE_ROOT</h1>
      </div>
      <div>
        <Button onClick={handleLogout} className="border border-[#1b8a0a] text-[#39FF14] hover:bg-[#2b0303] hover:border-red-500 font-mono text-xs px-3 py-1 cursor-pointer">
          DISCONNECT (SIGOUT)
        </Button>
      </div>
    </header>
  );
};

export default Header;

