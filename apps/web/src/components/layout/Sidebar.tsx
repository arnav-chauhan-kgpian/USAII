"use client";
import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard,
  MessageSquare,
  FileCheck2,
  FileText,
  FolderOpen,
  Users,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  Shield,
  LogOut,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Avatar } from "@sentinel/ui/components/Avatar";
import { Badge } from "@sentinel/ui/components/Badge";
import { clearCurrentUser } from "@/lib/currentUser";

interface NavItem {
  href: string;
  label: string;
  icon: React.ReactNode;
  badge?: string | number;
  badgeVariant?: "primary" | "error" | "warning";
}

const citizenNav: NavItem[] = [
  { href: "/dashboard",    label: "Dashboard",       icon: <LayoutDashboard size={18} /> },
  { href: "/check",        label: "Check Eligibility", icon: <FileCheck2 size={18} />, badge: "Live" },
  { href: "/conversation", label: "AI Case Worker",  icon: <MessageSquare size={18} />, badge: "New" },
  { href: "/eligibility",  label: "My Benefits",     icon: <Sparkles size={18} /> },
  { href: "/documents",    label: "Documents",       icon: <FolderOpen size={18} /> },
  { href: "/applications", label: "Applications",    icon: <FileText size={18} /> },
];

const adminNav: NavItem[] = [
  { href: "/reviews",  label: "Review Queue", icon: <FileCheck2 size={18} />, badge: 3, badgeVariant: "error" },
  { href: "/citizens", label: "Citizens",     icon: <Users size={18} /> },
];

interface SidebarProps {
  user?: { name: string; email: string; role: string };
}

export function Sidebar({ user }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();

  const handleLogout = async () => {
    clearCurrentUser();
    try {
      await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" });
    } catch {
      /* demo has no backend — clearing local session is enough */
    }
    window.location.href = "/login";
  };

  return (
    <motion.aside
      animate={{ width: collapsed ? 72 : 260 }}
      transition={{ type: "spring", stiffness: 300, damping: 30 }}
      className="fixed left-0 top-0 h-screen bg-surface border-r border-border z-sticky flex flex-col overflow-hidden"
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-border/60 flex-shrink-0">
        <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center flex-shrink-0 shadow-primary">
          <Shield size={16} className="text-white" />
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.15 }}
              className="min-w-0"
            >
              <p className="text-sm font-extrabold text-content-primary truncate leading-tight">
                Sentinel
              </p>
              <p className="text-2xs text-content-tertiary font-medium">AI Case Worker</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto no-scrollbar px-3 py-4 space-y-1">
        <NavSection items={citizenNav} collapsed={collapsed} pathname={pathname} />

        {user?.role !== "citizen" && (
          <>
            <div className="pt-4 pb-1">
              {!collapsed && (
                <p className="text-2xs font-semibold text-content-disabled uppercase tracking-wider px-3">
                  Admin
                </p>
              )}
            </div>
            <NavSection items={adminNav} collapsed={collapsed} pathname={pathname} />
          </>
        )}
      </nav>

      {/* User profile */}
      <div className="border-t border-border/60 p-3 flex-shrink-0">
        <Link
          href="/dashboard"
          className={cn("flex items-center gap-3 px-2 py-2 rounded-xl hover:bg-background transition-colors", collapsed && "justify-center px-0")}
        >
          <Avatar name={user?.name ?? "Guest"} size="sm" />
          <AnimatePresence>
            {!collapsed && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="min-w-0 flex-1"
              >
                <p className="text-sm font-semibold text-content-primary truncate leading-tight">
                  {user?.name ?? "Guest User"}
                </p>
                <p className="text-xs text-content-tertiary truncate">
                  {user?.email ?? ""}
                </p>
              </motion.div>
            )}
          </AnimatePresence>
        </Link>

        <button
          onClick={handleLogout}
          title="Log out"
          className={cn(
            "mt-1 flex items-center gap-3 w-full px-2 py-2 rounded-xl text-sm font-medium text-error hover:bg-error-light/40 transition-colors",
            collapsed && "justify-center px-0"
          )}
        >
          <LogOut size={16} className="flex-shrink-0" />
          {!collapsed && <span>Log out</span>}
        </button>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="absolute -right-3 top-20 w-6 h-6 rounded-full bg-surface border border-border shadow-sm flex items-center justify-center hover:bg-background transition-colors z-10"
        aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
      >
        {collapsed ? (
          <ChevronRight size={12} className="text-content-tertiary" />
        ) : (
          <ChevronLeft size={12} className="text-content-tertiary" />
        )}
      </button>
    </motion.aside>
  );
}

function NavSection({
  items,
  collapsed,
  pathname,
}: {
  items: NavItem[];
  collapsed: boolean;
  pathname: string;
}) {
  return (
    <>
      {items.map((item) => {
        const isActive = pathname === item.href || pathname.startsWith(item.href + "/");
        return (
          <Link key={item.href} href={item.href}>
            <motion.div
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-150 group relative",
                isActive
                  ? "bg-primary-50 text-primary-700"
                  : "text-content-secondary hover:bg-background hover:text-content-primary",
                collapsed && "justify-center px-2.5"
              )}
              whileHover={{ x: collapsed ? 0 : 2 }}
              transition={{ type: "spring", stiffness: 500, damping: 35 }}
            >
              {/* Active indicator */}
              {isActive && (
                <motion.div
                  layoutId="nav-active"
                  className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-5 rounded-r-full bg-primary"
                  transition={{ type: "spring", stiffness: 300, damping: 30 }}
                />
              )}

              <span className={cn("flex-shrink-0", isActive && "text-primary")}>
                {item.icon}
              </span>

              <AnimatePresence>
                {!collapsed && (
                  <motion.span
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="text-sm font-medium flex-1 truncate"
                  >
                    {item.label}
                  </motion.span>
                )}
              </AnimatePresence>

              {!collapsed && item.badge && (
                <Badge
                  variant={item.badgeVariant ?? "primary"}
                  className="text-2xs py-0 px-1.5"
                >
                  {item.badge}
                </Badge>
              )}

              {/* Tooltip when collapsed */}
              {collapsed && (
                <div className="absolute left-full ml-2 px-2.5 py-1.5 bg-content-primary text-white text-xs rounded-lg whitespace-nowrap opacity-0 pointer-events-none group-hover:opacity-100 transition-opacity z-tooltip shadow-lg">
                  {item.label}
                  <div className="absolute right-full top-1/2 -translate-y-1/2 border-4 border-transparent border-r-content-primary" />
                </div>
              )}
            </motion.div>
          </Link>
        );
      })}
    </>
  );
}
