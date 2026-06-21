"use client";
import React, { useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Sparkles, CheckCircle2, AlertTriangle, ArrowRight, DollarSign,
  FileText, Clock, Users, Heart, Award, Home,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ELIGIBILITY_RESULTS, TOTAL_MONTHLY_BENEFITS } from "../seed";
import { useDemoStore } from "../story/useDemoStore";
import { CountUp, ConfidenceCounter } from "../animations/CountUp";
import { scaledDelay } from "../mock_api/mock_client";
import { fadeInUp, popIn, staggerContainer } from "../animations/variants";

const PROGRAM_ICONS: Record<string, React.FC<{ size?: number; className?: string }>> = {
  SNAP:     Award,
  MEDICAID: Heart,
  CCDF:     Users,
  SECTION8: Home,
};

export function EligibilityScene() {
  const { nextStep, resultsRevealed, setResultsRevealed } = useDemoStore();

  // Auto-reveal cards one at a time
  useEffect(() => {
    if (resultsRevealed >= ELIGIBILITY_RESULTS.length) return;
    const t = setTimeout(
      () => setResultsRevealed(resultsRevealed + 1),
      scaledDelay(resultsRevealed === 0 ? 200 : 700),
    );
    return () => clearTimeout(t);
  }, [resultsRevealed]);

  const allRevealed = resultsRevealed >= ELIGIBILITY_RESULTS.length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <h2 className="text-3xl font-extrabold text-content-primary">Eligibility Results</h2>
        <p className="text-content-secondary mt-1">
          The AI ran Sarah's profile through 28 rules across 4 programs in under a second.
        </p>
      </motion.div>

      {/* Headline banner */}
      <motion.div
        initial={{ opacity: 0, y: 16, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ delay: 0.2, type: "spring", stiffness: 220, damping: 22 }}
        className="relative bg-gradient-to-r from-primary-600 via-primary-500 to-secondary-500 rounded-3xl p-6 text-white overflow-hidden shadow-primary-lg mb-6"
      >
        <div className="absolute inset-0 bg-gradient-to-br from-white/10 to-transparent" />
        <div className="absolute -right-12 -top-12 w-48 h-48 rounded-full bg-white/10 blur-3xl" />
        <div className="absolute -bottom-8 left-1/3 w-40 h-40 rounded-full bg-secondary-300/30 blur-3xl" />

        <div className="relative grid sm:grid-cols-[1fr,auto,auto,auto] gap-6 items-center">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center flex-shrink-0">
              <Sparkles size={24} className="text-white" />
            </div>
            <div>
              <p className="text-blue-100 text-xs font-medium uppercase tracking-wider">
                Total monthly benefits found
              </p>
              <p className="text-4xl font-extrabold font-mono">
                <CountUp to={TOTAL_MONTHLY_BENEFITS} prefix="$" duration={1.4} />
                <span className="text-xl font-medium text-blue-100">/mo</span>
              </p>
              <p className="text-2xs text-blue-200 mt-0.5">
                + free Medicaid coverage worth ~$1,200/month
              </p>
            </div>
          </div>
          <div className="hidden sm:block h-12 w-px bg-white/20" />
          <Stat label="Programs eligible" value={`${ELIGIBILITY_RESULTS.filter(r => r.eligible).length}/${ELIGIBILITY_RESULTS.length}`} />
          <div className="hidden sm:block h-12 w-px bg-white/20" />
          <Stat label="Annual value" value={`$${(TOTAL_MONTHLY_BENEFITS * 12).toLocaleString()}`} />
        </div>
      </motion.div>

      {/* Eligibility cards */}
      <div className="grid md:grid-cols-2 gap-4">
        {ELIGIBILITY_RESULTS.map((result, i) => (
          <AnimatePresence key={result.programCode}>
            {i < resultsRevealed && (
              <BenefitCard result={result} delay={i * 0.1} />
            )}
          </AnimatePresence>
        ))}
      </div>

      {/* Continue */}
      {allRevealed && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3"
        >
          <p className="text-sm text-content-tertiary">Want to know WHY Sarah qualifies?</p>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={nextStep}
            className="inline-flex items-center gap-2 bg-primary text-white font-semibold px-6 py-3 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all"
          >
            See the explainability
            <ArrowRight size={16} />
          </motion.button>
        </motion.div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-center">
      <p className="text-2xs text-blue-200 font-medium uppercase tracking-wider">{label}</p>
      <p className="text-2xl font-extrabold font-mono">{value}</p>
    </div>
  );
}

// ─── Benefit card ────────────────────────────────────────────────────────────

function BenefitCard({ result, delay }: { result: typeof ELIGIBILITY_RESULTS[number]; delay: number }) {
  const Icon = PROGRAM_ICONS[result.programCode] ?? Award;
  const confidenceColor: "success" | "warning" | "error" | "primary" =
    result.confidence >= 0.85 ? "success"
      : result.confidence >= 0.60 ? "warning"
      : "error";

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 30, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay, type: "spring", stiffness: 260, damping: 24 }}
      whileHover={{ y: -3 }}
      className="relative bg-surface rounded-2xl border border-border shadow-card overflow-hidden cursor-default"
    >
      {/* Top bar */}
      <div
        className={cn(
          "h-1.5",
          result.requiresHumanReview ? "bg-warning" : "bg-success",
        )}
      >
        <motion.div
          className="h-full"
          initial={{ width: 0 }}
          animate={{ width: `${result.confidence * 100}%` }}
          transition={{ duration: 0.9, ease: [0.4, 0, 0.2, 1], delay: 0.25 }}
          style={{
            background: result.requiresHumanReview
              ? "linear-gradient(90deg, #F59E0B, #D97706)"
              : "linear-gradient(90deg, #22C55E, #16A34A)",
          }}
        />
      </div>

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 mb-3">
          <div className="flex items-center gap-3">
            <div className={cn(
              "w-11 h-11 rounded-2xl flex items-center justify-center flex-shrink-0",
              result.requiresHumanReview ? "bg-warning-light" : "bg-success-light",
            )}>
              <Icon size={20} className={result.requiresHumanReview ? "text-warning-dark" : "text-success-dark"} />
            </div>
            <div>
              <div className="flex items-center gap-2 mb-0.5">
                <h3 className="text-base font-semibold text-content-primary">
                  {result.programCode}
                </h3>
                {result.alternativeNames.length > 0 && (
                  <span className="text-2xs text-content-tertiary font-medium">
                    (a.k.a. {result.alternativeNames[0]})
                  </span>
                )}
              </div>
              <p className="text-xs text-content-tertiary">{result.agency}</p>
            </div>
          </div>
          <Badge
            variant={result.requiresHumanReview ? "warning" : "success"}
            dot
            className="flex-shrink-0"
          >
            {result.requiresHumanReview ? "Soft review" : "Eligible"}
          </Badge>
        </div>

        {/* Benefit & confidence */}
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="bg-background rounded-xl p-3 border border-border/60">
            <div className="flex items-center gap-1.5">
              <DollarSign size={11} className="text-content-tertiary" />
              <span className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">
                Monthly value
              </span>
            </div>
            <p className="text-lg font-extrabold text-success-dark font-mono mt-1">
              {result.benefitDisplay}
            </p>
          </div>
          <div className="bg-background rounded-xl p-3 border border-border/60">
            <div className="flex items-center gap-1.5">
              <Sparkles size={11} className="text-content-tertiary" />
              <span className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">
                AI Confidence
              </span>
            </div>
            <div className="mt-1">
              <ConfidenceCounter value={result.confidence} color={confidenceColor} size="md" duration={1.0} />
            </div>
          </div>
        </div>

        {/* Reason */}
        <p className="text-sm text-content-secondary leading-relaxed line-clamp-2">
          {result.reasoning}
        </p>

        {/* Footer */}
        <div className="mt-4 pt-4 border-t border-border/60 flex items-center justify-between text-xs">
          <div className="flex items-center gap-3 text-content-tertiary">
            <span className="flex items-center gap-1">
              <FileText size={11} />
              {result.requiredDocuments.length} docs
            </span>
            <span className="flex items-center gap-1">
              <Clock size={11} />
              {result.typicalProcessingDays}d
            </span>
          </div>
          {result.requiresHumanReview && (
            <div className="flex items-center gap-1 text-warning-dark font-medium">
              <AlertTriangle size={11} />
              Reviewer to confirm
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
