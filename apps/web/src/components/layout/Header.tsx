"use client";
import React, { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  Bell, Search, X, CheckCircle2, Clock, AlertCircle,
  LayoutDashboard, Settings, LogOut, ChevronDown,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Avatar } from "@sentinel/ui/components/Avatar";
import { Badge } from "@sentinel/ui/components/Badge";
import { formatConfidence } from "@sentinel/ui/lib/utils";
import { clearCurrentUser } from "@/lib/currentUser";

interface Notification {
  id: string;
  type: "success" | "warning" | "info";
  title: string;
  description: string;
  time: string;
  read: boolean;
}

const MOCK_NOTIFICATIONS: Notification[] = [
  {
    id: "1",
    type: "success",
    title: "SNAP Eligibility Confirmed",
    description: "You qualify for up to $586/month in SNAP benefits.",
    time: "2m ago",
    read: false,
  },
  {
    id: "2",
    type: "warning",
    title: "Document Review Needed",
    description: "Your proof of income needs re-upload — file quality too low.",
    time: "1h ago",
    read: false,
  },
  {
    id: "3",
    type: "info",
    title: "Application Under Review",
    description: "A case worker is reviewing your Medicaid application.",
    time: "3h ago",
    read: true,
  },
];

interface HeaderProps {
  sidebarWidth?: number;
  user?: { name: string; email: string; role?: string };
}

export function Header({ sidebarWidth = 260, user }: HeaderProps) {
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [notifications, setNotifications] = useState<Notification[]>(MOCK_NOTIFICATIONS);
  const unread = notifications.filter((n) => !n.read).length;
  const markAllRead = () => setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));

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
    <motion.header
      animate={{ marginLeft: sidebarWidth }}
      transition={{ type: "spring", stiffness: 300, damping: 30 }}
      className="fixed top-0 right-0 left-0 h-16 bg-surface/80 backdrop-blur-xl border-b border-border/60 z-sticky flex items-center justify-between px-6"
      style={{ marginLeft: sidebarWidth }}
    >
      {/* Left: breadcrumb / search */}
      <div className="flex items-center gap-3">
        <AnimatePresence mode="wait">
          {searchOpen ? (
            <motion.div
              key="search"
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 280, opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              transition={{ type: "spring", stiffness: 300, damping: 30 }}
              className="overflow-hidden"
            >
              <div className="flex items-center gap-2 bg-background border border-border rounded-xl px-3 py-2">
                <Search size={14} className="text-content-tertiary flex-shrink-0" />
                <input
                  autoFocus
                  placeholder="Search benefits, applications…"
                  className="bg-transparent text-sm text-content-primary placeholder:text-content-disabled outline-none flex-1"
                />
                <button onClick={() => setSearchOpen(false)}>
                  <X size={14} className="text-content-tertiary hover:text-content-primary" />
                </button>
              </div>
            </motion.div>
          ) : (
            <motion.button
              key="search-btn"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSearchOpen(true)}
              className="flex items-center gap-2 text-content-tertiary hover:text-content-primary transition-colors px-3 py-2 rounded-xl hover:bg-background"
            >
              <Search size={16} />
              <span className="text-sm hidden sm:block">Search</span>
              <kbd className="hidden sm:inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-background-secondary border border-border text-2xs font-mono text-content-tertiary">
                ⌘K
              </kbd>
            </motion.button>
          )}
        </AnimatePresence>
      </div>

      {/* Right: notifications + profile */}
      <div className="flex items-center gap-2">
        {/* Notification bell */}
        <div className="relative">
          <button
            onClick={() => setNotifOpen(!notifOpen)}
            className="relative w-9 h-9 flex items-center justify-center rounded-xl hover:bg-background transition-colors text-content-secondary hover:text-content-primary"
            aria-label="Notifications"
          >
            <Bell size={18} />
            {unread > 0 && (
              <motion.span
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                className="absolute top-1.5 right-1.5 w-4 h-4 bg-error rounded-full flex items-center justify-center text-white text-2xs font-bold"
              >
                {unread}
              </motion.span>
            )}
          </button>

          <AnimatePresence>
            {notifOpen && (
              <>
                <div className="fixed inset-0 z-overlay" onClick={() => setNotifOpen(false)} />
                <motion.div
                  initial={{ opacity: 0, y: -8, scale: 0.95 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: -8, scale: 0.95 }}
                  transition={{ type: "spring", stiffness: 400, damping: 30 }}
                  className="absolute right-0 top-12 w-[360px] bg-surface rounded-2xl shadow-2xl border border-border z-popover overflow-hidden"
                >
                  <div className="flex items-center justify-between px-4 py-3 border-b border-border">
                    <h3 className="text-sm font-semibold text-content-primary">Notifications</h3>
                    {unread > 0 && (
                      <Badge variant="primary">{unread} new</Badge>
                    )}
                  </div>
                  <div className="divide-y divide-border/60 max-h-80 overflow-y-auto">
                    {notifications.map((n, i) => (
                      <motion.div
                        key={n.id}
                        initial={{ opacity: 0, x: 10 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.05 }}
                        className={cn(
                          "flex gap-3 px-4 py-3 hover:bg-background transition-colors cursor-pointer",
                          !n.read && "bg-primary-50/40"
                        )}
                      >
                        <div className="mt-0.5 flex-shrink-0">
                          {n.type === "success" && <CheckCircle2 size={16} className="text-success" />}
                          {n.type === "warning" && <AlertCircle size={16} className="text-warning" />}
                          {n.type === "info" && <Clock size={16} className="text-primary" />}
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-medium text-content-primary">{n.title}</p>
                          <p className="text-xs text-content-tertiary mt-0.5 leading-relaxed">{n.description}</p>
                          <p className="text-2xs text-content-disabled mt-1">{n.time}</p>
                        </div>
                        {!n.read && (
                          <span className="w-2 h-2 rounded-full bg-primary flex-shrink-0 mt-1.5" />
                        )}
                      </motion.div>
                    ))}
                  </div>
                  <div className="px-4 py-2.5 border-t border-border">
                    <button
                      onClick={markAllRead}
                      className="text-xs text-primary font-medium hover:text-primary-700 transition-colors"
                    >
                      Mark all as read
                    </button>
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </div>

        {/* Divider */}
        <div className="w-px h-5 bg-border mx-1" />

        {/* User avatar + profile menu */}
        <div className="relative">
          <button
            onClick={() => setProfileOpen((v) => !v)}
            aria-haspopup="menu"
            aria-expanded={profileOpen}
            className="flex items-center gap-2.5 px-2 py-1.5 rounded-xl hover:bg-background transition-colors group"
          >
            <Avatar name={user?.name ?? "Guest"} size="sm" />
            <div className="hidden sm:block text-left">
              <p className="text-xs font-semibold text-content-primary leading-tight group-hover:text-primary transition-colors">
                {user?.name ?? "Guest"}
              </p>
              <p className="text-2xs text-content-tertiary capitalize">{user?.role ?? "Citizen"}</p>
            </div>
            <ChevronDown
              size={14}
              className={cn(
                "text-content-tertiary transition-transform hidden sm:block",
                profileOpen && "rotate-180"
              )}
            />
          </button>

          <AnimatePresence>
            {profileOpen && (
              <>
                <div className="fixed inset-0 z-overlay" onClick={() => setProfileOpen(false)} />
                <motion.div
                  initial={{ opacity: 0, y: -8, scale: 0.95 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: -8, scale: 0.95 }}
                  transition={{ type: "spring", stiffness: 400, damping: 30 }}
                  role="menu"
                  className="absolute right-0 top-12 w-60 bg-surface rounded-2xl shadow-2xl border border-border z-popover overflow-hidden"
                >
                  <div className="px-4 py-3 border-b border-border">
                    <p className="text-sm font-semibold text-content-primary truncate">
                      {user?.name ?? "Guest"}
                    </p>
                    <p className="text-xs text-content-tertiary truncate">
                      {user?.email ?? "Not signed in"}
                    </p>
                  </div>
                  <div className="py-1.5">
                    <Link
                      href="/dashboard"
                      onClick={() => setProfileOpen(false)}
                      className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-content-secondary hover:bg-background hover:text-content-primary transition-colors"
                    >
                      <LayoutDashboard size={15} /> Dashboard
                    </Link>
                    <Link
                      href="/documents"
                      onClick={() => setProfileOpen(false)}
                      className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-content-secondary hover:bg-background hover:text-content-primary transition-colors"
                    >
                      <Settings size={15} /> My Documents
                    </Link>
                  </div>
                  <div className="border-t border-border py-1.5">
                    <button
                      onClick={handleLogout}
                      role="menuitem"
                      className="w-full flex items-center gap-2.5 px-4 py-2.5 text-sm text-error font-medium hover:bg-error-light/40 transition-colors"
                    >
                      <LogOut size={15} /> Log out
                    </button>
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </div>
      </div>
    </motion.header>
  );
}
