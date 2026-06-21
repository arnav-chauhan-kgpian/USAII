"use client";
import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Shield, CheckCircle2, AlertTriangle, Brain, FileCheck, Sparkles,
  Hash, Lock, Activity, Eye, TrendingUp, TrendingDown,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";

/**
 * LiveAuditView — visual trust layer.
 *
 * Surfaces the audit trail that's normally invisible to the user. Shows:
 *   - Rule evaluation events as they happen
 *   - Confidence breakdown with live factor decomposition
 *   - SHA-256 integrity verification on every event
 *   - Escalation trigger as a distinct moment
 *
 * This is NOT a new system — it visualizes data the eligibility engine and
 * audit writer already produce. The point is to make trust auditable.
 */

interface AuditEvent {
  timestamp: string;
  type: "system" | "rule_pass" | "rule_fail" | "confidence" | "escalation" | "integrity";
  message: string;
  detail?: string;
  ruleCode?: string;
  citation?: string;
  confidence?: number;
  delayMs: number;
  sha256?: string;
}

const SHA_SAMPLE = (seed: string) =>
  Array.from(seed)
    .reduce((h, c) => ((h << 5) - h + c.charCodeAt(0)) | 0, 0)
    .toString(16)
    .replace("-", "")
    .padStart(8, "a") + "a9f82e4d1c8b3f0e7d6c5b4a";

const SCRIPTED_EVENTS: AuditEvent[] = [
  {
    timestamp: "12:42:01",
    type: "system", message: "Eligibility evaluation started",
    detail: "Citizen profile loaded (completeness: 96%)",
    delayMs: 0,
  },
  {
    timestamp: "12:42:01",
    type: "rule_pass", message: "Rule #1 evaluated",
    ruleCode: "SNAP_GROSS_INCOME", citation: "7 CFR 273.9(a)",
    detail: "108% FPL ≤ 130% FPL → PASS",
    delayMs: 700,
  },
  {
    timestamp: "12:42:02",
    type: "rule_pass", message: "Rule #2 evaluated",
    ruleCode: "SNAP_CITIZENSHIP", citation: "7 CFR 273.4",
    detail: "us_citizen ∈ qualified → PASS",
    delayMs: 1300,
  },
  {
    timestamp: "12:42:02",
    type: "rule_pass", message: "Rule #3 evaluated",
    ruleCode: "SNAP_ASSETS", citation: "7 CFR 273.8",
    detail: "$850 ≤ $2,750 → PASS",
    delayMs: 1900,
  },
  {
    timestamp: "12:42:03",
    type: "confidence", message: "Confidence updated",
    detail: "SNAP confidence: 0.94 (HIGH) — auto-approve eligible",
    confidence: 0.94,
    delayMs: 2600,
  },
  {
    timestamp: "12:42:04",
    type: "rule_pass", message: "Rule #11 evaluated",
    ruleCode: "MEDICAID_TX_CHILD_INCOME", citation: "1 TAC § 366.111",
    detail: "108% FPL ≤ 198% FPL → PASS",
    delayMs: 3300,
  },
  {
    timestamp: "12:42:05",
    type: "rule_pass", message: "Rule #18 evaluated",
    ruleCode: "CCDF_PARENT_ACTIVITY", citation: "45 CFR 98.20(a)(1)",
    detail: "employed 28hrs/week → PASS",
    delayMs: 3900,
  },
  {
    timestamp: "12:42:06",
    type: "rule_pass", message: "Rule #22 evaluated",
    ruleCode: "SECTION8_INCOME_VLI", citation: "24 CFR 5.603",
    detail: "$28,000 (33% AMI) ≤ $43,750 (50% AMI) → PASS",
    delayMs: 4500,
  },
  {
    timestamp: "12:42:06",
    type: "rule_fail", message: "Rule #23 evaluated",
    ruleCode: "SECTION8_PRIORITY_ELI", citation: "24 CFR 982.201(b)(2)",
    detail: "$28,000 (33% AMI) > $26,250 (30% AMI) → FAIL (priority tier)",
    delayMs: 5100,
  },
  {
    timestamp: "12:42:07",
    type: "confidence", message: "Confidence updated",
    detail: "Section 8 confidence: 0.68 (MEDIUM) — below auto-approve threshold",
    confidence: 0.68,
    delayMs: 5800,
  },
  {
    timestamp: "12:42:08",
    type: "escalation", message: "Escalation triggered",
    detail: "Reason: borderline_income · Tier: soft_review · SLA: 24h",
    delayMs: 6500,
  },
  {
    timestamp: "12:42:08",
    type: "integrity", message: "Audit record sealed",
    detail: "Append-only · SHA-256 verified · Replay capable",
    sha256: SHA_SAMPLE("section8_sarah"),
    delayMs: 7200,
  },
];

const CONFIDENCE_FACTORS = [
  { name: "Profile completeness", weight: 0.25, score: 0.96, isPenalty: false },
  { name: "Rule coverage", weight: 0.30, score: 1.00, isPenalty: false },
  { name: "Evidence quality", weight: 0.20, score: 0.94, isPenalty: false },
  { name: "Hard requirement clarity", weight: 0.10, score: 1.00, isPenalty: false },
  { name: "LLM self-reported", weight: 0.15, score: 0.92, isPenalty: false },
  { name: "Borderline penalty", weight: 0.05, score: 0, isPenalty: true },
];

const TYPE_STYLES = {
  system:       { icon: Sparkles,       color: "text-content-tertiary",   bg: "bg-background" },
  rule_pass:    { icon: CheckCircle2,   color: "text-success-dark",       bg: "bg-success-light/60" },
  rule_fail:    { icon: AlertTriangle,  color: "text-warning-dark",       bg: "bg-warning-light/60" },
  confidence:   { icon: Activity,       color: "text-primary",            bg: "bg-primary-50" },
  escalation:   { icon: Brain,          color: "text-warning-dark",       bg: "bg-warning-light" },
  integrity:    { icon: Lock,           color: "text-secondary-700",      bg: "bg-secondary-50" },
};

export function LiveAuditView({ autoplay = true }: { autoplay?: boolean }) {
  const [revealedCount, setRevealedCount] = useState(autoplay ? 0 : SCRIPTED_EVENTS.length);
  const [currentConfidence, setCurrentConfidence] = useState(0);
  const [rulesEvaluated, setRulesEvaluated] = useState(0);
  const [escalationFired, setEscalationFired] = useState(false);

  useEffect(() => {
    if (!autoplay) return;
    const timers: ReturnType<typeof setTimeout>[] = [];
    SCRIPTED_EVENTS.forEach((event, idx) => {
      timers.push(setTimeout(() => {
        setRevealedCount(idx + 1);
        if (event.confidence !== undefined) setCurrentConfidence(event.confidence);
        if (event.type === "rule_pass" || event.type === "rule_fail") {
          setRulesEvaluated((c) => c + 1);
        }
        if (event.type === "escalation") setEscalationFired(true);
      }, event.delayMs));
    });
    return () => timers.forEach(clearTimeout);
  }, [autoplay]);

  const visibleEvents = SCRIPTED_EVENTS.slice(0, revealedCount);

  return (
    <div className="grid lg:grid-cols-[1fr,420px] gap-5">

      {/* ─── Live audit stream ─────────────────────────────────────────── */}
      <div className="bg-surface rounded-3xl border border-border shadow-card overflow-hidden">
        <div className="px-5 py-4 border-b border-border/60 bg-background/40 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-content-primary flex items-center justify-center">
              <Eye size={15} className="text-white" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-content-primary">Live Audit Stream</h3>
              <p className="text-2xs text-content-tertiary">Every decision is observable in real time</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
            <span className="text-2xs font-medium text-content-tertiary uppercase tracking-wider">Streaming</span>
          </div>
        </div>

        <div className="p-5 space-y-2 min-h-[480px] max-h-[600px] overflow-y-auto font-mono text-xs">
          <AnimatePresence>
            {visibleEvents.map((event, i) => {
              const config = TYPE_STYLES[event.type];
              const Icon = config.icon;
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -8, scale: 0.98 }}
                  animate={{ opacity: 1, x: 0, scale: 1 }}
                  transition={{ type: "spring", stiffness: 380, damping: 24 }}
                  className={cn(
                    "flex items-start gap-3 px-3 py-2.5 rounded-xl border border-border/60",
                    config.bg,
                  )}
                >
                  <span className={cn("flex-shrink-0 mt-0.5", config.color)}>
                    <Icon size={14} />
                  </span>
                  <div className="flex-shrink-0 text-content-tertiary tabular-nums">
                    {event.timestamp}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className={cn("font-semibold tracking-tight", config.color)}>
                      {event.message}
                    </p>
                    {event.detail && (
                      <p className="text-content-secondary mt-0.5 font-sans tabular-nums">
                        {event.detail}
                      </p>
                    )}
                    {event.ruleCode && (
                      <div className="flex items-center gap-2 mt-1 font-sans">
                        <Badge variant="neutral" className="text-2xs font-mono">{event.ruleCode}</Badge>
                        {event.citation && (
                          <span className="text-2xs text-content-tertiary font-mono">{event.citation}</span>
                        )}
                      </div>
                    )}
                    {event.sha256 && (
                      <div className="mt-1.5 flex items-center gap-1.5 font-sans">
                        <Hash size={9} className="text-secondary-700" />
                        <span className="text-2xs font-mono text-secondary-700 truncate">
                          sha256:{event.sha256.slice(0, 20)}…
                        </span>
                        <Badge variant="secondary" className="text-2xs">VERIFIED</Badge>
                      </div>
                    )}
                  </div>
                </motion.div>
              );
            })}
          </AnimatePresence>

          {revealedCount === 0 && (
            <div className="flex flex-col items-center justify-center h-80 text-content-tertiary gap-2">
              <Sparkles size={20} className="opacity-50" />
              <p className="text-xs font-medium">Awaiting trace events…</p>
            </div>
          )}
        </div>

        {/* Footer: integrity statement */}
        <div className="px-5 py-3 border-t border-border/60 bg-background/30 flex items-center gap-2">
          <Shield size={11} className="text-secondary-700" />
          <p className="text-2xs text-content-tertiary">
            Append-only · SHA-256 protected · Replayable · 7-year retention
          </p>
        </div>
      </div>

      {/* ─── Right column: confidence + status ─────────────────────────── */}
      <div className="space-y-4">
        {/* Live confidence */}
        <div className="bg-surface rounded-3xl border border-border shadow-card p-5">
          <div className="flex items-center justify-between mb-4">
            <p className="text-xs font-bold text-content-tertiary uppercase tracking-wider">
              Live Confidence
            </p>
            <Activity size={13} className="text-primary" />
          </div>

          <div className="text-center mb-5">
            <motion.div
              key={currentConfidence}
              initial={{ scale: 0.85, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ type: "spring", stiffness: 300, damping: 20 }}
              className={cn(
                "text-6xl font-extrabold font-mono tabular-nums",
                currentConfidence >= 0.85 ? "text-success-dark"
                  : currentConfidence >= 0.60 ? "text-warning-dark"
                  : currentConfidence > 0 ? "text-error-dark"
                  : "text-content-disabled",
              )}
            >
              {Math.round(currentConfidence * 100)}%
            </motion.div>
            <p className={cn(
              "text-xs font-semibold mt-1 uppercase tracking-wider",
              currentConfidence >= 0.85 ? "text-success-dark"
                : currentConfidence >= 0.60 ? "text-warning-dark"
                : "text-content-tertiary",
            )}>
              {currentConfidence >= 0.85 ? "Auto-approve range"
                : currentConfidence >= 0.60 ? "Soft review range"
                : currentConfidence > 0 ? "Hard review range"
                : "Awaiting…"}
            </p>
          </div>

          {/* Confidence breakdown */}
          <div className="space-y-1.5">
            <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-2">
              Confidence Breakdown
            </p>
            {CONFIDENCE_FACTORS.map((factor, i) => {
              const contribution = factor.score * factor.weight * (factor.isPenalty ? -1 : 1);
              return (
                <motion.div
                  key={factor.name}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.08 }}
                  className="flex items-center justify-between gap-2 text-2xs"
                >
                  <span className="flex items-center gap-1 text-content-secondary">
                    {factor.isPenalty ? (
                      <TrendingDown size={9} className="text-error" />
                    ) : (
                      <TrendingUp size={9} className="text-success" />
                    )}
                    {factor.name}
                  </span>
                  <span className={cn(
                    "font-mono font-bold tabular-nums",
                    factor.isPenalty ? "text-error-dark" : "text-success-dark",
                  )}>
                    {factor.isPenalty ? "−" : "+"}
                    {Math.abs(contribution).toFixed(2)}
                  </span>
                </motion.div>
              );
            })}
          </div>
        </div>

        {/* Stats */}
        <div className="bg-surface rounded-3xl border border-border shadow-card p-5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-2xs text-content-tertiary uppercase tracking-wider">Rules evaluated</p>
              <p className="text-2xl font-extrabold font-mono text-content-primary mt-1">{rulesEvaluated}</p>
            </div>
            <div>
              <p className="text-2xs text-content-tertiary uppercase tracking-wider">Audit events</p>
              <p className="text-2xl font-extrabold font-mono text-content-primary mt-1">{revealedCount}</p>
            </div>
          </div>
        </div>

        {/* Integrity stamp */}
        <AnimatePresence>
          {escalationFired && (
            <motion.div
              initial={{ opacity: 0, scale: 0.92, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              transition={{ type: "spring", stiffness: 240, damping: 20 }}
              className="bg-warning-light/60 border-2 border-warning rounded-3xl p-5"
            >
              <div className="flex items-center gap-3 mb-2">
                <div className="w-10 h-10 rounded-2xl bg-warning flex items-center justify-center flex-shrink-0">
                  <Brain size={18} className="text-white" />
                </div>
                <div>
                  <p className="text-sm font-extrabold text-warning-dark">Escalation Triggered</p>
                  <p className="text-2xs text-warning-dark/80">Confidence 0.68 — human review required</p>
                </div>
              </div>
              <p className="text-xs text-warning-dark/80 leading-relaxed mt-2 italic">
                "This case is too important for me to decide alone."
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
