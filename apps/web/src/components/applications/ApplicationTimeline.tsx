"use client";
import React from "react";
import { motion } from "framer-motion";
import {
  Sparkles,
  FileCheck2,
  FileText,
  Users,
  CheckCircle2,
  Clock,
  AlertCircle,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";

type TimelineStatus = "completed" | "active" | "pending" | "error";

interface TimelineStep {
  id: string;
  label: string;
  description: string;
  status: TimelineStatus;
  completedAt?: string;
  estimatedTime?: string;
  icon: React.ReactNode;
}

const STEPS: TimelineStep[] = [
  {
    id: "eligibility",
    label: "Eligibility Check",
    description: "AI analyzed your profile against 50+ programs and confirmed SNAP eligibility at 94% confidence.",
    status: "completed",
    completedAt: "Today, 2:14 PM",
    icon: <Sparkles size={16} />,
  },
  {
    id: "documents",
    label: "Document Collection",
    description: "3 of 4 required documents verified. Awaiting utility bill re-upload.",
    status: "active",
    icon: <FileCheck2 size={16} />,
  },
  {
    id: "application",
    label: "Application Submission",
    description: "Your SNAP application is 90% pre-filled. Review and submit when documents are complete.",
    status: "pending",
    estimatedTime: "~5 minutes",
    icon: <FileText size={16} />,
  },
  {
    id: "review",
    label: "Agency Review",
    description: "The USDA will review your application. You may be contacted for additional information.",
    status: "pending",
    estimatedTime: "30 days",
    icon: <Users size={16} />,
  },
  {
    id: "approved",
    label: "Approved",
    description: "Benefits will be loaded to your EBT card within 30 days of approval.",
    status: "pending",
    icon: <CheckCircle2 size={16} />,
  },
];

const statusStyles: Record<TimelineStatus, {
  circle: string;
  dot: string;
  connector: string;
  badgeVariant: "success" | "primary" | "neutral" | "error";
  badgeLabel: string;
}> = {
  completed: {
    circle: "bg-primary border-primary",
    dot: "bg-primary",
    connector: "bg-primary",
    badgeVariant: "success",
    badgeLabel: "Complete",
  },
  active: {
    circle: "bg-white border-primary shadow-primary",
    dot: "bg-primary",
    connector: "bg-border",
    badgeVariant: "primary",
    badgeLabel: "In Progress",
  },
  pending: {
    circle: "bg-white border-border",
    dot: "bg-border",
    connector: "bg-border",
    badgeVariant: "neutral",
    badgeLabel: "Pending",
  },
  error: {
    circle: "bg-error-light border-error",
    dot: "bg-error",
    connector: "bg-border",
    badgeVariant: "error",
    badgeLabel: "Action Required",
  },
};

interface ApplicationTimelineProps {
  programName?: string;
}

export function ApplicationTimeline({ programName = "SNAP" }: ApplicationTimelineProps) {
  return (
    <div className="bg-surface rounded-2xl border border-border shadow-card p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-base font-semibold text-content-primary">Application Progress</h3>
          <p className="text-xs text-content-tertiary mt-0.5">{programName} Food Benefits</p>
        </div>
        <Badge variant="primary" dot>Step 2 of 5</Badge>
      </div>

      <div className="space-y-0">
        {STEPS.map((step, index) => {
          const isLast = index === STEPS.length - 1;
          const config = statusStyles[step.status];

          return (
            <motion.div
              key={step.id}
              initial={{ opacity: 0, x: -16 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{
                delay: index * 0.1,
                type: "spring",
                stiffness: 300,
                damping: 24,
              }}
              className="flex gap-4"
            >
              {/* Left: circle + connector */}
              <div className="flex flex-col items-center">
                <motion.div
                  className={cn(
                    "w-9 h-9 rounded-full border-2 flex items-center justify-center flex-shrink-0 z-10",
                    config.circle
                  )}
                  animate={step.status === "active" ? {
                    boxShadow: ["0 0 0 0px rgba(37,99,235,0.3)", "0 0 0 8px rgba(37,99,235,0)", "0 0 0 0px rgba(37,99,235,0)"]
                  } : {}}
                  transition={{ repeat: Infinity, duration: 2 }}
                >
                  {step.status === "completed" ? (
                    <CheckCircle2 size={16} className="text-white" />
                  ) : step.status === "active" ? (
                    <span className="text-primary">{step.icon}</span>
                  ) : step.status === "error" ? (
                    <AlertCircle size={16} className="text-error" />
                  ) : (
                    <span className="text-content-disabled">{step.icon}</span>
                  )}
                </motion.div>

                {!isLast && (
                  <div className="w-0.5 flex-1 my-1 rounded-full overflow-hidden bg-border min-h-[24px]">
                    <motion.div
                      className={cn("w-full rounded-full", config.connector)}
                      initial={{ height: 0 }}
                      animate={{
                        height: step.status === "completed" ? "100%" : "0%",
                      }}
                      transition={{ duration: 0.5, delay: 0.4 + index * 0.1 }}
                    />
                  </div>
                )}
              </div>

              {/* Right: content */}
              <div className={cn("pb-6 pt-1 flex-1", isLast && "pb-0")}>
                <div className="flex items-start justify-between gap-3">
                  <p
                    className={cn(
                      "text-sm font-semibold",
                      step.status === "active" ? "text-content-primary" :
                      step.status === "completed" ? "text-content-secondary" :
                      "text-content-disabled"
                    )}
                  >
                    {step.label}
                  </p>
                  <Badge variant={config.badgeVariant} className="flex-shrink-0 text-2xs">
                    {config.badgeLabel}
                  </Badge>
                </div>

                <p className={cn(
                  "text-xs mt-1 leading-relaxed",
                  step.status === "pending" ? "text-content-disabled" : "text-content-secondary"
                )}>
                  {step.description}
                </p>

                {/* Timestamp or estimate */}
                {step.completedAt && (
                  <div className="flex items-center gap-1 mt-1.5">
                    <CheckCircle2 size={10} className="text-success" />
                    <span className="text-2xs text-success-dark font-medium">{step.completedAt}</span>
                  </div>
                )}
                {step.estimatedTime && step.status === "pending" && (
                  <div className="flex items-center gap-1 mt-1.5">
                    <Clock size={10} className="text-content-tertiary" />
                    <span className="text-2xs text-content-tertiary">Est. {step.estimatedTime}</span>
                  </div>
                )}

                {/* Active step CTA */}
                {step.status === "active" && (
                  <motion.a
                    href="/conversation"
                    whileHover={{ scale: 1.01 }}
                    whileTap={{ scale: 0.98 }}
                    className="mt-3 inline-flex items-center gap-2 text-xs font-semibold text-primary bg-primary-50 border border-primary-200 px-3 py-1.5 rounded-xl hover:bg-primary-100 transition-colors"
                  >
                    Continue
                    <span>→</span>
                  </motion.a>
                )}
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
