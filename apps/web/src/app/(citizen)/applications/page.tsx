"use client";
import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { FileText, Plus, Clock, CheckCircle2 } from "lucide-react";
import { ApplicationTimeline } from "@/components/applications/ApplicationTimeline";
import { staggerContainer, staggerItem } from "@/lib/animations";

const APPLICATIONS = [
  { program: "SNAP", status: "In progress", color: "primary" as const },
  { program: "Medicaid", status: "Under review", color: "warning" as const },
];

export default function ApplicationsPage() {
  return (
    <div className="space-y-8 max-w-4xl">
      <motion.div variants={staggerContainer} initial="hidden" animate="visible">
        <motion.div variants={staggerItem} className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-extrabold text-content-primary">Applications</h1>
            <p className="text-sm text-content-secondary mt-0.5">
              Track every benefit application from submission to approval.
            </p>
          </div>
          <Link
            href="/check"
            className="inline-flex items-center gap-2 bg-primary text-white font-semibold text-sm px-4 py-2.5 rounded-xl shadow-primary hover:bg-primary-700 transition-all"
          >
            <Plus size={16} /> New application
          </Link>
        </motion.div>

        {/* Summary chips */}
        <motion.div variants={staggerItem} className="flex flex-wrap gap-3 mt-5">
          <Chip icon={<FileText size={14} />} label="2 active applications" />
          <Chip icon={<Clock size={14} />} label="1 awaiting documents" />
          <Chip icon={<CheckCircle2 size={14} className="text-success" />} label="SNAP nearly complete" />
        </motion.div>
      </motion.div>

      {/* Timelines per application */}
      <div className="space-y-6">
        {APPLICATIONS.map((app, i) => (
          <motion.div
            key={app.program}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 + i * 0.1 }}
            className="bg-surface rounded-2xl border border-border shadow-card p-6"
          >
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-content-primary">{app.program} Application</h2>
              <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-primary-50 text-primary">
                {app.status}
              </span>
            </div>
            <ApplicationTimeline programName={app.program} />
          </motion.div>
        ))}
      </div>
    </div>
  );
}

function Chip({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-2 bg-surface border border-border rounded-xl px-3 py-2 text-sm text-content-secondary">
      {icon}
      {label}
    </span>
  );
}
