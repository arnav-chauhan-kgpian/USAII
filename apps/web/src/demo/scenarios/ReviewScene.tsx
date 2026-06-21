"use client";
import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Inbox, FolderOpen, FileText, CheckCircle2, Calculator, Award,
  AlertTriangle, ArrowRight, Sparkles, Users, Shield, Heart,
  Brain, Eye, Hash,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { DEMO_REVIEWER, DEMO_CASE, REVIEWER_ACTION, REVIEWER_ANIMATION_STEPS } from "../seed/review";
import { useDemoStore } from "../story/useDemoStore";
import { scaledDelay } from "../mock_api/mock_client";

const ICON_MAP: Record<string, React.FC<{ size?: number; className?: string }>> = {
  Inbox, FolderOpen, FileText, CheckCircle2, Calculator, Award,
};

/**
 * The emotional climax of the demo.
 *
 * Three beats:
 *   1. The AI's moment of restraint   — "this case is too important for me to decide alone"
 *   2. The human reviewer's decision  — Maria approves with care
 *   3. The handoff back to Sarah      — the citizen sees a human reviewed their case
 *
 * Confetti is in the next scene. THIS scene is the soul of the product.
 */
export function ReviewScene() {
  const { nextStep, reviewSubStep, setReviewSubStep } = useDemoStore();
  const [climaxRevealed, setClimaxRevealed] = useState(false);

  // Reveal climax statement first, THEN auto-advance through workflow steps
  useEffect(() => {
    const t = setTimeout(() => setClimaxRevealed(true), scaledDelay(900));
    return () => clearTimeout(t);
  }, []);

  useEffect(() => {
    if (!climaxRevealed) return;
    if (reviewSubStep >= REVIEWER_ANIMATION_STEPS.length) return;
    const t = setTimeout(() => setReviewSubStep(reviewSubStep + 1), scaledDelay(900));
    return () => clearTimeout(t);
  }, [reviewSubStep, climaxRevealed]);

  const approved = reviewSubStep >= REVIEWER_ANIMATION_STEPS.length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">

      {/* ─── BEAT 1: The AI's moment of restraint ────────────────────────── */}
      <ClimaxBanner revealed={climaxRevealed} />

      {/* ─── BEAT 2: The handoff visualization ───────────────────────────── */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: climaxRevealed ? 1 : 0 }}
        transition={{ delay: 0.3 }}
        className="grid lg:grid-cols-[1fr,380px] gap-6 mt-8"
      >
        {/* Reviewer dashboard */}
        <div className="bg-surface rounded-3xl border border-border shadow-card overflow-hidden">
          {/* Reviewer header */}
          <div className="px-5 py-4 border-b border-border/60 bg-background/50 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-secondary-500 to-secondary-600 flex items-center justify-center text-white text-sm font-extrabold shadow-md">
                {DEMO_REVIEWER.initials}
              </div>
              <div>
                <p className="text-sm font-semibold text-content-primary">{DEMO_REVIEWER.name}</p>
                <p className="text-2xs text-content-tertiary">{DEMO_REVIEWER.title} · {DEMO_REVIEWER.location}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Badge variant="success" dot>On shift</Badge>
              <div className="hidden sm:flex items-center gap-2 text-2xs text-content-tertiary">
                <Shield size={11} />
                <span>{DEMO_REVIEWER.qualityScore * 100}% quality</span>
              </div>
            </div>
          </div>

          <div className="p-5">
            {/* AI-confidence ribbon */}
            <motion.div
              initial={{ opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="flex items-center justify-between gap-4 p-3.5 rounded-xl bg-warning-light/50 border border-warning/30 mb-4"
            >
              <div className="flex items-center gap-2">
                <AlertTriangle size={14} className="text-warning-dark flex-shrink-0" />
                <span className="text-sm font-semibold text-warning-dark">
                  AI confidence: {Math.round(DEMO_CASE.aiConfidence * 100)}% — soft review tier
                </span>
              </div>
              <Badge variant="warning">SLA: {DEMO_CASE.hoursRemaining}h remaining</Badge>
            </motion.div>

            {/* AI's one-paragraph summary */}
            <div className="p-4 rounded-xl bg-background border border-border/60 mb-4">
              <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-1.5 flex items-center gap-1.5">
                <Sparkles size={9} />
                AI Summary (reviewer reads this first)
              </p>
              <p className="text-sm text-content-secondary leading-relaxed">
                {DEMO_CASE.oneParagraphSummary}
              </p>
            </div>

            {/* AI recommendation + why */}
            <div className="grid sm:grid-cols-2 gap-3 mb-4">
              <div className="p-4 rounded-xl bg-primary-50/60 border border-primary-200">
                <p className="text-2xs font-bold text-primary uppercase tracking-wider mb-1">AI Recommendation</p>
                <p className="text-sm font-semibold text-content-primary">Approve (standard queue)</p>
                <p className="text-xs text-content-secondary mt-2 leading-relaxed">{DEMO_CASE.aiRecommendationRationale}</p>
              </div>
              <div className="p-4 rounded-xl bg-background border border-border/60">
                <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-1">Why escalated</p>
                <ul className="text-xs text-content-secondary mt-2 space-y-1">
                  <li>• Income at 33% AMI (just above 30% priority threshold)</li>
                  <li>• Borderline case — automated decision risky</li>
                  <li>• Section 8 has long waitlist — accuracy matters</li>
                </ul>
              </div>
            </div>

            {/* Maria's review workflow */}
            <div className="p-4 rounded-xl bg-background-secondary/50 border border-border/60">
              <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-3">
                Maria's review workflow
              </p>
              <div className="space-y-2">
                {REVIEWER_ANIMATION_STEPS.map((step, i) => {
                  const Icon = ICON_MAP[step.icon] ?? FileText;
                  const isActive = i === reviewSubStep;
                  const isComplete = i < reviewSubStep;
                  return (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.5 + i * 0.05 }}
                      className={cn(
                        "flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all",
                        isActive && "bg-primary-50 border border-primary-200",
                        isComplete && "opacity-70",
                      )}
                    >
                      <div className={cn(
                        "w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0",
                        isComplete ? "bg-success text-white"
                          : isActive ? "bg-primary text-white shadow-primary"
                          : "bg-background border-2 border-border",
                      )}>
                        {isComplete ? (
                          <CheckCircle2 size={13} />
                        ) : (
                          <Icon size={12} className={isActive ? "" : "text-content-tertiary"} />
                        )}
                      </div>
                      <span className={cn(
                        "text-sm font-medium",
                        isComplete ? "text-content-secondary"
                          : isActive ? "text-content-primary"
                          : "text-content-tertiary",
                      )}>
                        {step.label}
                      </span>
                      {isActive && (
                        <motion.div
                          animate={{ scale: [1, 1.3, 1] }}
                          transition={{ repeat: Infinity, duration: 1.5 }}
                          className="ml-auto w-2 h-2 rounded-full bg-primary"
                        />
                      )}
                    </motion.div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* ─── Decision panel ──────────────────────────────────────────── */}
        <AnimatePresence mode="wait">
          {!approved ? (
            <motion.div
              key="waiting"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="bg-surface rounded-3xl border border-border shadow-card p-5 h-fit"
            >
              <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-3">
                Maria's Notes
              </p>
              <div className="space-y-3">
                <div className="h-16 rounded-xl shimmer" />
                <div className="grid grid-cols-3 gap-2">
                  {[1, 2, 3].map((i) => (
                    <div key={i} className="h-10 rounded-lg shimmer" />
                  ))}
                </div>
              </div>
              {/* The empathetic stamp */}
              <div className="mt-5 pt-4 border-t border-border/60">
                <p className="text-2xs text-content-tertiary italic leading-relaxed">
                  Sarah doesn't see "AI" anywhere in her dashboard right now.
                  She sees "your case is being reviewed by a person."
                </p>
              </div>
            </motion.div>
          ) : (
            <ApprovedCard onContinue={nextStep} />
          )}
        </AnimatePresence>
      </motion.div>

      {/* ─── BEAT 3: Citizen handoff message ────────────────────────────── */}
      {approved && <CitizenHandoff onContinue={nextStep} />}
    </div>
  );
}

// ─── BEAT 1 ──────────────────────────────────────────────────────────────────

function ClimaxBanner({ revealed }: { revealed: boolean }) {
  return (
    <AnimatePresence>
      {!revealed ? (
        <motion.div
          key="setup"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="text-center py-16"
        >
          <motion.div
            animate={{ scale: [1, 1.06, 1] }}
            transition={{ repeat: Infinity, duration: 1.6, ease: "easeInOut" }}
            className="inline-flex items-center justify-center w-16 h-16 rounded-3xl bg-warning-light shadow-md mb-6"
          >
            <Brain size={28} className="text-warning-dark" />
          </motion.div>
          <p className="text-sm font-semibold text-content-tertiary uppercase tracking-widest">
            Section 8 confidence: 68% · below auto-approve threshold
          </p>
        </motion.div>
      ) : (
        <motion.div
          key="climax"
          initial={{ opacity: 0, y: 20, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ type: "spring", stiffness: 180, damping: 22 }}
          className="relative bg-content-primary text-white rounded-3xl overflow-hidden shadow-2xl"
        >
          <div className="absolute inset-0 bg-gradient-to-br from-warning/20 via-transparent to-primary/20" />
          <div className="absolute -top-12 -right-12 w-48 h-48 rounded-full bg-warning/20 blur-3xl" />

          <div className="relative px-8 py-10 lg:py-12 grid lg:grid-cols-[1fr,auto] gap-6 items-center">
            <div>
              <div className="flex items-center gap-2 mb-3">
                <Sparkles size={12} className="text-warning" />
                <span className="text-2xs font-bold text-warning uppercase tracking-widest">
                  The AI says
                </span>
              </div>
              <h2 className="text-3xl lg:text-4xl font-extrabold leading-[1.15] text-balance">
                "This case is too important for me to decide alone."
              </h2>
              <p className="text-base text-white/70 mt-4 leading-relaxed max-w-2xl">
                Section 8 housing has a multi-year waitlist. Getting this wrong means Sarah and her kids
                could be denied access for years. The AI is 68% confident — and 68% is not enough when
                someone's home is on the line. Escalating to a senior reviewer now.
              </p>
            </div>
            <div className="flex flex-col items-center gap-2 flex-shrink-0">
              <div className="w-20 h-20 rounded-3xl bg-warning flex items-center justify-center shadow-lg">
                <Heart size={32} className="text-white" />
              </div>
              <span className="text-2xs text-white/60 uppercase tracking-widest font-bold">
                Escalation
              </span>
            </div>
          </div>

          {/* Footer with audit stamp */}
          <div className="relative px-8 py-3 border-t border-white/10 bg-black/20 flex items-center gap-2">
            <Hash size={10} className="text-white/40" />
            <p className="text-2xs text-white/60 font-mono">
              audit.case_escalated · sha256:a9f82e4d…1c8b3f0e · integrity verified
            </p>
            <Badge variant="warning" className="ml-auto text-2xs">SOFT_REVIEW</Badge>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ─── Approved card ────────────────────────────────────────────────────────────

function ApprovedCard({ onContinue }: { onContinue: () => void }) {
  return (
    <motion.div
      key="approved"
      initial={{ opacity: 0, x: 20, scale: 0.95 }}
      animate={{ opacity: 1, x: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 240, damping: 22 }}
      className="bg-surface rounded-3xl border-2 border-success/40 shadow-2xl overflow-hidden h-fit"
    >
      <div className="h-1.5 bg-gradient-to-r from-success to-success-dark" />
      <div className="p-5">
        <div className="flex items-center gap-3 mb-4">
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: "spring", stiffness: 500, damping: 18 }}
            className="w-12 h-12 rounded-2xl bg-success flex items-center justify-center shadow-lg"
          >
            <Award size={22} className="text-white" />
          </motion.div>
          <div>
            <p className="text-base font-extrabold text-success-dark">Approved</p>
            <p className="text-2xs text-content-tertiary">
              By {DEMO_REVIEWER.name} · {Math.round(REVIEWER_ACTION.timeSpentSeconds / 60)}m review time
            </p>
          </div>
        </div>

        <div className="bg-success-light/40 border border-success/20 rounded-xl p-3.5 mb-4">
          <p className="text-2xs font-bold text-success-dark uppercase tracking-wider mb-1.5">
            Maria's Notes
          </p>
          <p className="text-xs text-success-dark leading-relaxed">
            {REVIEWER_ACTION.reviewerNotes}
          </p>
        </div>

        <div className="grid grid-cols-3 gap-2 mb-4">
          <DecisionStat label="Action" value="Approve" />
          <DecisionStat label="Agreed w/ AI" value="Yes" />
          <DecisionStat label="Time spent" value="4m 7s" />
        </div>

        {/* Audit checksum */}
        <div className="p-3 rounded-xl bg-background border border-border/60">
          <div className="flex items-center justify-between mb-1">
            <span className="text-2xs font-bold text-content-tertiary uppercase tracking-wider">
              Audit recorded
            </span>
            <div className="flex items-center gap-1 text-2xs text-success-dark">
              <Shield size={9} />
              Integrity verified
            </div>
          </div>
          <p className="text-2xs font-mono text-content-tertiary truncate">
            audit_id: a8f1…d4e9 · checksum: sha256
          </p>
        </div>
      </div>
    </motion.div>
  );
}

// ─── BEAT 3: Citizen-side handoff ────────────────────────────────────────────

function CitizenHandoff({ onContinue }: { onContinue: () => void }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.7 }}
      className="mt-8"
    >
      <div className="bg-gradient-to-br from-primary-600 via-primary-500 to-secondary-500 text-white rounded-3xl p-7 overflow-hidden relative">
        <div className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
        <div className="relative grid lg:grid-cols-[1fr,auto] gap-6 items-center">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Eye size={12} className="text-blue-200" />
              <span className="text-2xs font-bold text-blue-200 uppercase tracking-widest">
                What Sarah sees
              </span>
            </div>
            <h3 className="text-2xl font-extrabold leading-tight">
              "A senior case worker reviewed your application and approved it."
            </h3>
            <p className="text-blue-100 text-sm mt-3 leading-relaxed max-w-xl">
              Sarah doesn't see "AI." She sees a person. The system was designed so the
              human moment matters most, not the algorithmic one.
            </p>
          </div>
          <motion.button
            whileHover={{ scale: 1.03 }}
            whileTap={{ scale: 0.97 }}
            onClick={onContinue}
            className="bg-white text-primary font-bold text-sm px-6 py-3 rounded-2xl shadow-lg hover:shadow-xl transition-all flex items-center gap-2 flex-shrink-0"
          >
            See Sarah's results
            <ArrowRight size={15} />
          </motion.button>
        </div>
      </div>
    </motion.div>
  );
}

function DecisionStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-background rounded-lg p-2.5 border border-border/60 text-center">
      <p className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">{label}</p>
      <p className="text-xs font-bold text-content-primary mt-0.5">{value}</p>
    </div>
  );
}
