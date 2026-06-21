"use client";
import React, { useState } from "react";
import { motion } from "framer-motion";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { pageTransition } from "@/lib/animations";

interface AppLayoutProps {
  children: React.ReactNode;
  user?: { name: string; email: string; role: string };
}

export function AppLayout({ children, user }: AppLayoutProps) {
  const [sidebarWidth, setSidebarWidth] = useState(260);

  return (
    <div className="min-h-screen bg-background flex">
      <Sidebar user={user} />
      <div
        className="flex-1 flex flex-col transition-all duration-300"
        style={{ marginLeft: sidebarWidth }}
      >
        <Header sidebarWidth={sidebarWidth} user={user} />
        <motion.main
          variants={pageTransition}
          initial="initial"
          animate="animate"
          exit="exit"
          className="flex-1 pt-16 overflow-auto"
        >
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
            {children}
          </div>
        </motion.main>
      </div>
    </div>
  );
}
