"use client";

import React from "react";
import { Sun, Moon, LogOut } from "lucide-react";
import { useTheme } from "next-themes";
import { Button } from "@/components/ui/button";
import { Dialog, DialogFooter } from "@/components/ui/dialog";
import api from "@/lib/api";
import { useState } from "react";

const Header = () => {
  const { setTheme, theme } = useTheme();
  const [isLogoutOpen, setIsLogoutOpen] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  const handleLogout = async () => {
    try {
      setIsLoggingOut(true);
      await api.post("/auth/logout", {}, undefined, true);
    } catch (err) {
      console.error("Logout failed:", err);
    } finally {
      localStorage.removeItem("access_token");
      window.location.href = "/sign-in";
    }
  };

  return (
    <header className="flex h-16 items-center justify-between border-b bg-card px-6">
      <div />
      <div className="flex items-center gap-4">
        <Button
          variant="ghost"
          size="icon"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          <Sun className="h-4 w-4 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
          <Moon className="absolute h-4 w-4 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
          <span className="sr-only">Toggle theme</span>
        </Button>
        <Button
          variant="ghost"
          size="sm"
          className="text-secondary hover:text-error"
          onClick={() => setIsLogoutOpen(true)}
        >
          <LogOut className="mr-2 h-4 w-4" />
          Logout
        </Button>
        <div className="h-8 w-8 rounded-full bg-muted/30" />
      </div>

      <Dialog
        open={isLogoutOpen}
        onClose={() => setIsLogoutOpen(false)}
        title="Confirm Logout"
        description="Are you sure you want to log out?"
      >
        <DialogFooter>
          <Button variant="outline" onClick={() => setIsLogoutOpen(false)} disabled={isLoggingOut}>
            Cancel
          </Button>
          <Button variant="destructive" className="bg-error hover:bg-error/90 text-white" onClick={handleLogout} disabled={isLoggingOut}>
            {isLoggingOut ? "Logging out..." : "Log out"}
          </Button>
        </DialogFooter>
      </Dialog>
    </header>
  );
};

export default Header;
