"use client";
import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { useCurrentUser } from "@/lib/currentUser";
import {
  Sparkles,
  FileText,
  FolderOpen,
  TrendingUp,
  ArrowRight,
  CheckCircle2,
  Clock,
  AlertCircle,
  DollarSign,
  MessageSquare,
  ChevronRight,
} from "lucide-react";
import { cn, formatCurrency, formatConfidence } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";
import { staggerContainer, staggerItem } from "@/lib/animations";
import { ApplicationTimeline } from "@/components/applications/ApplicationTimeline";
import { HumanReviewCard } from "@/components/dashboard/HumanReviewCard";

// ─── Stat card ────────────────────────────────────────────────────────────────

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  icon: React.ReactNode;
  trend?: string;
  trendUp?: boolean;
  color?: "primary" | "secondary" | "success" | "warning";
}

function StatCard({ label, value, sublabel, icon, trend, trendUp, color = "primary" }: StatCardProps) {
  const colorStyles = {
    primary:   { bg: "bg-primary-50", icon: "text-primary", value: "text-primary" },
    secondary: { bg: "bg-secondary-50", icon: "text-secondary-600", value: "text-secondary-700" },
    success:   { bg: "bg-success-light", icon: "text-success-dark", value: "text-success-dark" },
    warning:   { bg: "bg-warning-light", icon: "text-warning-dark", value: "text-warning-dark" },
  };
  const c = colorStyles[color];

  return (
    <motion.div
      variants={staggerItem}
      whileHover={{ y: -2 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      className="bg-surface rounded-2xl border border-border/60 shadow-card p-5 cursor-default"
    >
      <div className="flex items-start justify-between gap-3">
        <div className={cn("w-10 h-10 rounded-2xl flex items-center justify-center flex-shrink-0", c.bg)}>
          <span className={c.icon}>{icon}</span>
        </div>
        {trend && (
          <span className={cn(
            "text-2xs font-semibold px-2 py-0.5 rounded-full",
            trendUp ? "bg-success-light text-success-dark" : "bg-error-light text-error-dark"
          )}>
            {trendUp ? "↑" : "↓"} {trend}
          </span>
        )}
      </div>
      <div className="mt-3">
        <p className={cn("text-2xl font-extrabold font-mono", c.value)}>{value}</p>
        <p className="text-sm font-medium text-content-secondary mt-0.5">{label}</p>
        {sublabel && <p className="text-xs text-content-tertiary mt-0.5">{sublabel}</p>}
      </div>
    </motion.div>
  );
}

// ─── Recent activity ──────────────────────────────────────────────────────────

const RECENT_ACTIVITY = [
  {
    id: "1",
    type: "eligibility",
    title: "SNAP eligibility confirmed",
    description: "94% confidence · $586/month estimated",
    time: "2 hours ago",
    icon: <Sparkles size={14} />,
    color: "success",
  },
  {
    id: "2",
    type: "document",
    title: "Proof of income verified",
    description: "Pay stub from Acme Corp · OCR confidence 91%",
    time: "3 hours ago",
    icon: <CheckCircle2 size={14} />,
    color: "success",
  },
  {
    id: "3",
    type: "review",
    title: "Medicaid sent for human review",
    description: "Confidence 58% · Expected: 24 hours",
    time: "4 hours ago",
    icon: <Clock size={14} />,
    color: "warning",
  },
  {
    id: "4",
    type: "document",
    title: "Utility bill needs re-upload",
    description: "Image quality too low for OCR",
    time: "5 hours ago",
    icon: <AlertCircle size={14} />,
    color: "error",
  },
];

const activityColors = {
  success: { dot: "bg-success", bg: "bg-success-light/50", text: "text-success-dark" },
  warning: { dot: "bg-warning", bg: "bg-warning-light/50", text: "text-warning-dark" },
  error:   { dot: "bg-error",   bg: "bg-error-light/50",   text: "text-error-dark" },
  primary: { dot: "bg-primary", bg: "bg-primary-50",       text: "text-primary" },
};

export default function DashboardPage() {
  const currentUser = useCurrentUser({ name: "there", email: "", role: "citizen" });
  const firstName = currentUser.name.split(" ")[0];
  return (
    <div className="space-y-8">
      {/* Page header */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="space-y-1"
      >
        <motion.div variants={staggerItem}>
          <h1 className="text-3xl font-extrabold text-content-primary">
            Good morning, {firstName} 👋
          </h1>
        </motion.div>
        <motion.p variants={staggerItem} className="text-content-secondary">
          You have <strong className="text-primary">4 benefits</strong> you likely qualify for.
          Complete your documents to apply.
        </motion.p>
      </motion.div>

      {/* Stats row */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="grid grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <StatCard
          label="Monthly Benefits Found"
          value="$986"
          sublabel="Across 4 programs"
          icon={<DollarSign size={18} />}
          color="success"
          trend="New"
          trendUp={true}
        />
        <StatCard
          label="Applications In Progress"
          value={2}
          sublabel="1 ready to submit"
          icon={<FileText size={18} />}
          color="primary"
        />
        <StatCard
          label="Documents Uploaded"
          value="3/4"
          sublabel="1 pending upload"
          icon={<FolderOpen size={18} />}
          color="warning"
        />
        <StatCard
          label="AI Confidence (avg)"
          value="88%"
          sublabel="Across checked programs"
          icon={<TrendingUp size={18} />}
          color="secondary"
        />
      </motion.div>

      {/* Main content grid */}
      <div className="grid lg:grid-cols-3 gap-6">

        {/* Left col: quick actions + activity */}
        <div className="lg:col-span-2 space-y-6">

          {/* Quick start AI chat */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="relative bg-gradient-to-br from-primary-600 to-secondary-500 rounded-2xl p-5 text-white overflow-hidden"
          >
            <div className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
            <div className="absolute -right-8 -top-8 w-32 h-32 rounded-full bg-white/10 blur-2xl" />
            <div className="relative flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-white/20 flex items-center justify-center">
                  <MessageSquare size={22} className="text-white" />
                </div>
                <div>
                  <p className="font-semibold">Continue with AI Case Worker</p>
                  <p className="text-sm text-blue-100 mt-0.5">
                    Upload your utility bill to unlock SNAP application
                  </p>
                </div>
              </div>
              <motion.a
                href="/conversation"
                whileHover={{ scale: 1.03 }}
                whileTap={{ scale: 0.97 }}
                className="flex items-center gap-2 bg-white text-primary font-semibold text-sm px-4 py-2.5 rounded-xl shadow-md hover:shadow-lg flex-shrink-0 transition-shadow"
              >
                Continue
                <ArrowRight size={15} />
              </motion.a>
            </div>
          </motion.div>

          {/* Benefits summary */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.25 }}
            className="bg-surface rounded-2xl border border-border shadow-card p-5"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-semibold text-content-primary">Your Benefits</h3>
              <Link href="/eligibility" className="text-xs text-primary font-medium flex items-center gap-1 hover:gap-2 transition-all">
                View all <ChevronRight size={12} />
              </Link>
            </div>
            <div className="space-y-3">
              {[
                { name: "SNAP Food Benefits", confidence: 0.94, amount: 586, status: "eligible" },
                { name: "Medicaid", confidence: 0.89, amount: null, status: "review" },
                { name: "CHIP (children)", confidence: 0.92, amount: null, status: "eligible" },
                { name: "TANF Cash Assistance", confidence: 0.76, amount: 400, status: "eligible" },
              ].map((benefit, i) => (
                <motion.div
                  key={benefit.name}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.3 + i * 0.05 }}
                  className="flex items-center gap-4 py-2.5 border-b border-border/40 last:border-0"
                >
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <p className="text-sm font-medium text-content-primary">{benefit.name}</p>
                      {benefit.status === "review" && (
                        <Badge variant="warning" className="text-2xs">Review</Badge>
                      )}
                    </div>
                    <ConfidenceMeter score={benefit.confidence} size="sm" showLabel={false} />
                  </div>
                  {benefit.amount && (
                    <span className="text-sm font-bold text-success-dark font-mono flex-shrink-0">
                      {formatCurrency(benefit.amount)}/mo
                    </span>
                  )}
                  <Link href="/applications" className="text-xs text-primary font-medium flex-shrink-0 hover:text-primary-700">
                    Apply →
                  </Link>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Recent activity */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
            className="bg-surface rounded-2xl border border-border shadow-card p-5"
          >
            <h3 className="text-base font-semibold text-content-primary mb-4">Recent Activity</h3>
            <div className="space-y-3">
              {RECENT_ACTIVITY.map((item, i) => {
                const c = activityColors[item.color as keyof typeof activityColors];
                return (
                  <motion.div
                    key={item.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.4 + i * 0.05 }}
                    className="flex items-start gap-3"
                  >
                    <div className={cn("w-7 h-7 rounded-xl flex items-center justify-center flex-shrink-0 mt-0.5", c.bg)}>
                      <span className={c.text}>{item.icon}</span>
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-content-primary">{item.title}</p>
                      <p className="text-xs text-content-tertiary mt-0.5">{item.description}</p>
                    </div>
                    <span className="text-2xs text-content-disabled flex-shrink-0 mt-0.5">{item.time}</span>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        </div>

        {/* Right col: timeline + review card */}
        <div className="space-y-5">
          <motion.div
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.3 }}
          >
            <ApplicationTimeline />
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.4 }}
          >
            <HumanReviewCard
              reviewId="r1"
              programName="Medicaid"
              aiConfidence={0.58}
              escalationReason="Mixed income sources from multiple employers in the same household make income verification uncertain."
              estimatedReviewHours={18}
              priority="medium"
              caseWorkerName="Maria Santos"
            />
          </motion.div>
        </div>
      </div>
    </div>
  );
}
