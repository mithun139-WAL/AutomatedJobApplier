"use client";

import React from "react";
import {
  LayoutDashboard,
  FileText,
  Briefcase,
  KanbanSquare,
  ClipboardCheck,
  BarChart2,
  Settings,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { usePathname } from "next/navigation";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/resumes", label: "Resume", icon: FileText },
  { href: "/jobs", label: "Jobs", icon: Briefcase },
  { href: "/applications", label: "Applications", icon: KanbanSquare },
  { href: "/interviews", label: "Interviews", icon: ClipboardCheck },
  { href: "/analytics", label: "Analytics", icon: BarChart2 },
];

const NavItem = React.memo(function NavItem({
  href,
  label,
  icon: Icon,
  isActive,
  isCollapsed,
}: {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  isActive: boolean;
  isCollapsed: boolean;
}) {
  return (
    <li>
      <Link href={href} prefetch={true}>
        <Button
          variant={isActive ? "secondary" : "ghost"}
          className={cn(
            "w-full justify-start cursor-pointer",
            isCollapsed && "justify-center px-0"
          )}
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span className={cn("ml-3 truncate", isCollapsed && "hidden")}>{label}</span>
        </Button>
      </Link>
    </li>
  );
});

const Sidebar = () => {
  const pathname = usePathname();
  const [isCollapsed, setIsCollapsed] = React.useState(false);

  return (
    <div
      className={cn(
        "relative flex h-full flex-col border-r bg-card p-4 transition-all duration-200",
        isCollapsed ? "w-20" : "w-64"
      )}
    >
      <div className="flex items-center gap-3">
        <div className="h-8 w-8 rounded-lg bg-primary flex items-center justify-center shrink-0">
          <Briefcase className="h-4 w-4 text-primary-foreground" />
        </div>
        <span className={cn("font-semibold text-foreground transition-opacity", isCollapsed && "opacity-0 w-0 overflow-hidden")}>
          Career OS
        </span>
      </div>

      <nav className="mt-8 flex flex-1 flex-col">
        <ul className="flex flex-1 flex-col gap-1">
          {navItems.map(({ href, label, icon }) => {
            const isActive = href === "/" ? pathname === "/" : pathname.startsWith(href);
            return (
              <NavItem
                key={href}
                href={href}
                label={label}
                icon={icon}
                isActive={isActive}
                isCollapsed={isCollapsed}
              />
            );
          })}
        </ul>
      </nav>

      <div className="mt-auto">
        <Link href="/settings" prefetch={true}>
          <Button
            variant={pathname.startsWith("/settings") ? "secondary" : "ghost"}
            className={cn("w-full justify-start cursor-pointer", isCollapsed && "justify-center px-0")}
          >
            <Settings className="h-4 w-4 shrink-0" />
            <span className={cn("ml-3 truncate", isCollapsed && "hidden")}>Settings</span>
          </Button>
        </Link>
      </div>

      <button
        onClick={() => setIsCollapsed(!isCollapsed)}
        className="absolute -right-3 top-8 flex h-6 w-6 items-center justify-center rounded-full border border-border bg-card text-secondary hover:text-foreground transition-colors cursor-pointer"
      >
        {isCollapsed ? <ChevronRight className="h-3 w-3" /> : <ChevronLeft className="h-3 w-3" />}
      </button>
    </div>
  );
};

export default Sidebar;
