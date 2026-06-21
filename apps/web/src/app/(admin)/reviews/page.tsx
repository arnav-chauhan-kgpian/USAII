"use client";
import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Edit3,
  Clock,
  User,
  Filter,
  Search,
  Sparkles,
  ChevronDown,
  Brain,
} from "lucide-react";
import { cn, formatConfidence } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceRing } from "@sentinel/ui/components/ConfidenceMeter";
import { Avatar } from "@sentinel/ui/components/Avatar";
import { staggerContainer, staggerItem } from "@/lib/animations";

type Priority = "urgent" | "high" | "medium" | "low";
type ReviewStatus = "pending" | "in_progress" | "completed";

interface Review {
  id: string;
  citizenName: string;
  citizenId: string;
  programName: string;
  aiConfidence: number;
  escalationReason: string;
  priority: Priority;
  status: ReviewStatus;
  hoursRemaining: number;
  slaStatus: "ok" | "warning" | "critical" | "breached";
  createdAt: string;
}

const MOCK_REVIEWS: Review[] = [
  {
    id: "r1",
    citizenName: "Maria Garcia",
    citizenId: "c001",
    programName: "Medicaid",
    aiConfidence: 0.48,
    escalationReason: "Citizen reports self-employment income inconsistent with bank statements. Income verification ambiguous.",
    priority: "urgent",
    status: "pending",
    hoursRemaining: 2.5,
    slaStatus: "critical",
    createdAt: "2h ago",
  },
  {
    id: "r2",
    citizenName: "James Wilson",
    citizenId: "c002",
    programName: "SSI",
    aiConfidence: 0.57,
    escalationReason: "Disability documentation incomplete. Medical records do not fully establish qualifying condition.",
    priority: "high",
    status: "in_progress",
    hoursRemaining: 6,
    slaStatus: "warning",
    createdAt: "5h ago",
  },
  {
    id: "r3",
    citizenName: "Sarah Johnson",
    citizenId: "c003",
    programName: "SNAP",
    aiConfidence: 0.62,
    escalationReason: "Household composition change mid-certification period. AI uncertain about retroactive adjustments.",
    priority: "medium",
    status: "pending",
    hoursRemaining: 18,
    slaStatus: "ok",
    createdAt: "3h ago",
  },
  {
    id: "r4",
    citizenName: "Robert Chen",
    citizenId: "c004",
    programName: "TANF",
    aiConfidence: 0.71,
    escalationReason: "Soft review: Confidence slightly below auto-approve threshold. Income appears borderline.",
    priority: "low",
    status: "pending",
    hoursRemaining: 22,
    slaStatus: "ok",
    createdAt: "1h ago",
  },
];

const priorityConfig: Record<Priority, { label: string; variant: "error" | "warning" | "primary" | "neutral"; bar: string }> = {
  urgent: { label: "Urgent",  variant: "error",   bar: "bg-error" },
  high:   { label: "High",    variant: "warning", bar: "bg-warning" },
  medium: { label: "Medium",  variant: "primary", bar: "bg-primary" },
  low:    { label: "Low",     variant: "neutral", bar: "bg-content-disabled" },
};

const slaConfig = {
  ok:       "text-success-dark bg-success-light",
  warning:  "text-warning-dark bg-warning-light",
  critical: "text-error-dark bg-error-light",
  breached: "text-error-dark bg-error-light font-bold",
};

export default function ReviewQueuePage() {
  const [selectedReview, setSelectedReview] = useState<Review | null>(null);
  const [filter, setFilter] = useState<"all" | Priority | ReviewStatus>("all");
  const [decision, setDecision] = useState<"approved" | "rejected" | "modified" | null>(null);
  const [notes, setNotes] = useState("");
  const [toast, setToast] = useState("");

  const submitDecision = () => {
    if (!decision || notes.length < 10 || !selectedReview) return;
    setToast(`Decision recorded: ${selectedReview.citizenName} — ${decision}.`);
    setSelectedReview(null);
    setDecision(null);
    setNotes("");
    setTimeout(() => setToast(""), 4000);
  };

  const filtered = MOCK_REVIEWS.filter((r) => {
    if (filter === "all") return true;
    return r.priority === filter || r.status === filter;
  });

  return (
    <div className="flex gap-6 h-[calc(100vh-4rem)] relative">

      {toast && (
        <div className="absolute top-2 left-1/2 -translate-x-1/2 z-popover bg-success text-white text-sm font-medium px-4 py-2.5 rounded-xl shadow-lg">
          {toast}
        </div>
      )}

      {/* Left: queue list */}
      <div className="w-[380px] flex-shrink-0 flex flex-col gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-content-primary">Review Queue</h1>
          <p className="text-sm text-content-secondary mt-0.5">
            {MOCK_REVIEWS.filter((r) => r.status === "pending").length} cases awaiting decision
          </p>
        </div>

        {/* Search */}
        <div className="flex items-center gap-2 bg-surface border border-border rounded-xl px-3 py-2.5">
          <Search size={14} className="text-content-tertiary" />
          <input
            placeholder="Search citizens, programs…"
            className="flex-1 bg-transparent text-sm text-content-primary placeholder:text-content-disabled outline-none"
          />
        </div>

        {/* Filter */}
        <div className="flex gap-1.5 flex-wrap">
          {["all", "urgent", "high", "medium", "pending", "in_progress"].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f as typeof filter)}
              className={cn(
                "px-2.5 py-1 rounded-lg text-xs font-medium capitalize transition-colors",
                filter === f
                  ? "bg-primary text-white"
                  : "bg-surface border border-border text-content-secondary hover:border-primary-300"
              )}
            >
              {f.replace("_", " ")}
            </button>
          ))}
        </div>

        {/* List */}
        <div className="flex-1 overflow-y-auto no-scrollbar space-y-2 pb-4">
          <AnimatePresence>
            {filtered.map((review, i) => {
              const pConfig = priorityConfig[review.priority];
              const isSelected = selectedReview?.id === review.id;

              return (
                <motion.button
                  key={review.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.05 }}
                  onClick={() => { setSelectedReview(review); setDecision(null); setNotes(""); }}
                  className={cn(
                    "w-full text-left bg-surface rounded-2xl border overflow-hidden shadow-card hover:shadow-card-hover transition-all duration-200 group",
                    isSelected ? "border-primary ring-2 ring-primary-200" : "border-border/60"
                  )}
                >
                  <div className={cn("h-1", pConfig.bar)} />
                  <div className="p-4">
                    <div className="flex items-start justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <Avatar name={review.citizenName} size="sm" />
                        <div>
                          <p className="text-sm font-semibold text-content-primary">{review.citizenName}</p>
                          <p className="text-xs text-content-tertiary">{review.programName}</p>
                        </div>
                      </div>
                      <div className="flex flex-col items-end gap-1">
                        <Badge variant={pConfig.variant} className="text-2xs">{pConfig.label}</Badge>
                        <span className={cn("text-2xs px-1.5 py-0.5 rounded-full font-medium", slaConfig[review.slaStatus])}>
                          {review.hoursRemaining < 1
                            ? "< 1h left"
                            : `${review.hoursRemaining}h left`
                          }
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      <ConfidenceRing score={review.aiConfidence} size={40} strokeWidth={4} />
                      <p className="text-xs text-content-secondary leading-relaxed line-clamp-2 flex-1">
                        {review.escalationReason}
                      </p>
                    </div>

                    <div className="flex items-center justify-between mt-3 pt-2 border-t border-border/40">
                      <span className="text-2xs text-content-disabled">{review.createdAt}</span>
                      <Badge
                        variant={review.status === "in_progress" ? "primary" : "neutral"}
                        dot
                        className="text-2xs capitalize"
                      >
                        {review.status.replace("_", " ")}
                      </Badge>
                    </div>
                  </div>
                </motion.button>
              );
            })}
          </AnimatePresence>
        </div>
      </div>

      {/* Right: detail panel */}
      <div className="flex-1 min-w-0 overflow-y-auto no-scrollbar">
        <AnimatePresence mode="wait">
          {selectedReview ? (
            <motion.div
              key={selectedReview.id}
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -16 }}
              className="space-y-5 pb-8"
            >
              {/* Header */}
              <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <Avatar name={selectedReview.citizenName} size="lg" />
                    <div>
                      <h2 className="text-xl font-extrabold text-content-primary">{selectedReview.citizenName}</h2>
                      <p className="text-sm text-content-secondary">{selectedReview.programName} · Case #{selectedReview.id}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <ConfidenceRing score={selectedReview.aiConfidence} size={64} strokeWidth={6} />
                  </div>
                </div>
              </div>

              {/* AI context */}
              <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
                <h3 className="text-sm font-semibold text-content-primary mb-3 flex items-center gap-2">
                  <Brain size={15} className="text-primary" />
                  AI Escalation Context
                </h3>
                <div className="bg-warning-light/50 border border-warning/20 rounded-xl p-4">
                  <p className="text-sm text-warning-dark leading-relaxed">{selectedReview.escalationReason}</p>
                </div>

                <div className="grid grid-cols-3 gap-3 mt-4">
                  {[
                    { label: "AI Confidence", value: formatConfidence(selectedReview.aiConfidence), sub: "Below auto threshold" },
                    { label: "SLA Deadline", value: `${selectedReview.hoursRemaining}h remaining`, sub: selectedReview.slaStatus === "critical" ? "⚠️ Critical" : "On track" },
                    { label: "Priority", value: selectedReview.priority, sub: "Case classification" },
                  ].map(({ label, value, sub }) => (
                    <div key={label} className="bg-background rounded-xl p-3 border border-border/60">
                      <p className="text-2xs text-content-tertiary font-medium">{label}</p>
                      <p className="text-sm font-bold text-content-primary mt-0.5 capitalize">{value}</p>
                      <p className="text-2xs text-content-tertiary mt-0.5">{sub}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Decision panel */}
              <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
                <h3 className="text-sm font-semibold text-content-primary mb-4">Your Decision</h3>

                <div className="grid grid-cols-3 gap-3 mb-4">
                  {[
                    { value: "approved" as const, label: "Approve",  icon: <CheckCircle2 size={16} />, color: "text-success border-success bg-success-light hover:bg-success/20" },
                    { value: "rejected" as const, label: "Reject",   icon: <XCircle size={16} />,      color: "text-error border-error bg-error-light hover:bg-error/20" },
                    { value: "modified" as const, label: "Modify",   icon: <Edit3 size={16} />,         color: "text-warning-dark border-warning bg-warning-light hover:bg-warning/20" },
                  ].map(({ value, label, icon, color }) => (
                    <motion.button
                      key={value}
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setDecision(value)}
                      className={cn(
                        "flex flex-col items-center gap-2 py-4 rounded-2xl border-2 font-semibold text-sm transition-all duration-150",
                        color,
                        decision === value ? "ring-2 ring-offset-1" : "opacity-70 hover:opacity-100"
                      )}
                    >
                      {icon}
                      {label}
                    </motion.button>
                  ))}
                </div>

                <div className="space-y-3">
                  <textarea
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Add review notes (required)… Explain your decision with reference to the citizen's information and applicable regulations."
                    rows={4}
                    className="w-full bg-background border border-border rounded-xl px-4 py-3 text-sm text-content-primary placeholder:text-content-disabled outline-none focus:ring-2 focus:ring-primary-500/30 focus:border-primary-400 transition-all resize-none"
                  />

                  <motion.button
                    onClick={submitDecision}
                    whileHover={{ scale: decision && notes.length > 10 ? 1.01 : 1 }}
                    whileTap={{ scale: decision && notes.length > 10 ? 0.98 : 1 }}
                    disabled={!decision || notes.length < 10}
                    className={cn(
                      "w-full flex items-center justify-center gap-2 py-3 rounded-xl font-semibold text-sm transition-all duration-200",
                      decision && notes.length >= 10
                        ? "bg-primary text-white shadow-primary hover:bg-primary-700 hover:shadow-primary-lg"
                        : "bg-background-secondary text-content-disabled cursor-not-allowed"
                    )}
                  >
                    Submit Decision
                    {decision && <ChevronDown size={15} className="-rotate-90" />}
                  </motion.button>
                </div>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="empty"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="h-full flex flex-col items-center justify-center text-center gap-4 pb-16"
            >
              <div className="w-16 h-16 rounded-2xl bg-background-secondary flex items-center justify-center">
                <Sparkles size={28} className="text-content-tertiary" />
              </div>
              <div>
                <p className="text-base font-semibold text-content-secondary">Select a case to review</p>
                <p className="text-sm text-content-tertiary mt-1">
                  Click any case from the queue to see full details and submit your decision.
                </p>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
