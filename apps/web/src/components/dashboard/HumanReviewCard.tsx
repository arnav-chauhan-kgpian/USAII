"use client";
import React, { useState } from "react";
import { motion } from "framer-motion";
import {
  Users,
  Clock,
  AlertTriangle,
  ArrowRight,
  Brain,
  MessageSquare,
  Shield,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceRing } from "@sentinel/ui/components/ConfidenceMeter";

interface HumanReviewCardProps {
  reviewId: string;
  programName: string;
  aiConfidence: number;
  escalationReason: string;
  estimatedReviewHours: number;
  priority: "low" | "medium" | "high" | "urgent";
  caseWorkerId?: string;
  caseWorkerName?: string;
  onEscalate?: () => void;
  onViewDetail?: () => void;
}

const priorityConfig = {
  low:    { label: "Low priority",    variant: "neutral" as const,  bar: "bg-content-disabled" },
  medium: { label: "Medium priority", variant: "primary" as const,  bar: "bg-primary" },
  high:   { label: "High priority",   variant: "warning" as const,  bar: "bg-warning" },
  urgent: { label: "Urgent",          variant: "error" as const,    bar: "bg-error" },
};

export function HumanReviewCard({
  programName,
  aiConfidence,
  escalationReason,
  estimatedReviewHours,
  priority,
  caseWorkerName,
  onEscalate,
  onViewDetail,
}: HumanReviewCardProps) {
  const pConfig = priorityConfig[priority];
  const [expedited, setExpedited] = useState(false);

  // Sensible default actions when the parent doesn't pass handlers, so the
  // buttons always do something visible.
  const handleViewDetail = onViewDetail ?? (() => { window.location.href = "/conversation"; });
  const handleEscalate =
    onEscalate ?? (() => setExpedited(true));

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.97 }}
      animate={{ opacity: 1, scale: 1 }}
      className="bg-surface rounded-2xl border border-warning/40 shadow-card overflow-hidden"
    >
      {/* Priority bar */}
      <div className={cn("h-1.5", pConfig.bar)} />

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 mb-4">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-2xl bg-warning-light flex items-center justify-center flex-shrink-0">
              <Users size={18} className="text-warning-dark" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-content-primary">
                Case Worker Review Required
              </h3>
              <p className="text-xs text-content-tertiary mt-0.5">{programName}</p>
            </div>
          </div>
          <Badge variant={pConfig.variant}>{pConfig.label}</Badge>
        </div>

        {/* AI confidence explanation */}
        <div className="flex items-center gap-4 mb-4">
          <ConfidenceRing score={aiConfidence} size={52} strokeWidth={5} />
          <div>
            <p className="text-xs font-semibold text-content-primary">AI Confidence Too Low</p>
            <p className="text-xs text-content-secondary mt-1 leading-relaxed max-w-xs">
              {escalationReason}
            </p>
          </div>
        </div>

        {/* Why review needed */}
        <div className="bg-warning-light/50 border border-warning/20 rounded-xl p-3.5 mb-4">
          <p className="text-xs font-semibold text-warning-dark mb-1.5 flex items-center gap-1.5">
            <Brain size={12} />
            Why a human is reviewing this
          </p>
          <p className="text-xs text-warning-dark/80 leading-relaxed">
            The AI detected ambiguous income sources that require manual verification against SNAP eligibility criteria. A certified case worker will review and make the final determination.
          </p>
        </div>

        {/* Status info */}
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="bg-background rounded-xl p-3 border border-border/60">
            <div className="flex items-center gap-1.5 mb-1">
              <Clock size={12} className="text-content-tertiary" />
              <span className="text-2xs text-content-tertiary font-medium">Expected wait</span>
            </div>
            <p className="text-sm font-bold text-content-primary">
              {estimatedReviewHours < 24
                ? `${estimatedReviewHours} hours`
                : `${Math.round(estimatedReviewHours / 24)} days`
              }
            </p>
          </div>
          <div className="bg-background rounded-xl p-3 border border-border/60">
            <div className="flex items-center gap-1.5 mb-1">
              <Shield size={12} className="text-content-tertiary" />
              <span className="text-2xs text-content-tertiary font-medium">Case worker</span>
            </div>
            <p className="text-sm font-bold text-content-primary">
              {caseWorkerName ?? "Assigning…"}
            </p>
          </div>
        </div>

        {/* Actions */}
        {expedited ? (
          <div className="flex items-center gap-2 bg-success-light/60 border border-success/30 text-success-dark text-xs font-semibold py-2.5 px-3 rounded-xl">
            <AlertTriangle size={13} />
            Review expedited — {caseWorkerName ?? "a case worker"} will prioritize this case.
          </div>
        ) : (
          <div className="flex gap-2">
            <button
              onClick={handleViewDetail}
              className="flex-1 flex items-center justify-center gap-2 bg-background border border-border text-content-secondary text-xs font-semibold py-2.5 rounded-xl hover:bg-background-secondary hover:text-content-primary transition-colors"
            >
              <MessageSquare size={13} />
              Contact support
            </button>
            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              onClick={handleEscalate}
              className="flex-1 flex items-center justify-center gap-2 bg-warning text-white text-xs font-semibold py-2.5 rounded-xl hover:bg-warning-dark transition-colors shadow-sm"
            >
              <AlertTriangle size={13} />
              Expedite Review
              <ArrowRight size={12} />
            </motion.button>
          </div>
        )}
      </div>
    </motion.div>
  );
}
