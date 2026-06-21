"use client";
import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Brain, CheckCircle2, XCircle, BookOpen, ArrowRight, Sparkles,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";
import { ELIGIBILITY_RESULTS } from "../seed";
import { useDemoStore } from "../story/useDemoStore";
import { staggerContainer, fadeInUp, fadeIn } from "../animations/variants";

const REASONING_TRACE = [
  {
    step: 1,
    thought: "Computed Federal Poverty Level for 3-person household in Texas",
    evidence: "$28,000 / $25,820 FPL (2026 guidelines) = 108% FPL",
    weight: 0.30,
    citation: "HHS 2026 Federal Poverty Guidelines",
  },
  {
    step: 2,
    thought: "Compared income to SNAP gross income threshold",
    evidence: "108% FPL < 130% FPL threshold → passes",
    weight: 0.25,
    citation: "7 CFR 273.9(a)",
  },
  {
    step: 3,
    thought: "Verified citizenship requirement",
    evidence: "Citizen reported US citizenship → passes",
    weight: 0.15,
    citation: "7 CFR 273.4",
  },
  {
    step: 4,
    thought: "Checked countable resources against asset limit",
    evidence: "Bank balance $850 < $2,750 limit → passes",
    weight: 0.15,
    citation: "7 CFR 273.8",
  },
  {
    step: 5,
    thought: "Estimated benefit amount using SNAP formula",
    evidence: "Max allotment ($766) - 30% net income contribution ≈ $740/month",
    weight: 0.15,
    citation: "7 CFR 273.10",
  },
];

const TABS = ["why_eligible", "rules", "reasoning", "missing"] as const;
type Tab = (typeof TABS)[number];

export function ExplainabilityScene() {
  const { nextStep } = useDemoStore();
  const [activeTab, setActiveTab] = useState<Tab>("why_eligible");
  const snap = ELIGIBILITY_RESULTS[0];  // Focus on SNAP

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <h2 className="text-3xl font-extrabold text-content-primary">Why am I eligible?</h2>
        <p className="text-content-secondary mt-1">
          Every decision traces to a specific regulation. The AI never says "trust me."
        </p>
      </motion.div>

      {/* Program selector pill */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="inline-flex items-center gap-2 bg-success-light/50 border border-success/30 rounded-xl px-3 py-2 mb-6"
      >
        <CheckCircle2 size={14} className="text-success-dark" />
        <span className="text-sm font-semibold text-success-dark">
          SNAP — {snap.benefitDisplay} ({Math.round(snap.confidence * 100)}% confidence)
        </span>
      </motion.div>

      <div className="bg-surface rounded-3xl border border-border shadow-card overflow-hidden">
        {/* Tab bar */}
        <div className="flex border-b border-border/60 overflow-x-auto">
          {[
            { id: "why_eligible" as Tab, label: "Why I qualify", icon: CheckCircle2, count: 3 },
            { id: "rules" as Tab, label: "Rules matched", icon: BookOpen, count: snap.rulesMatched.length },
            { id: "reasoning" as Tab, label: "AI reasoning trace", icon: Brain, count: REASONING_TRACE.length },
            { id: "missing" as Tab, label: "Missing info", icon: XCircle, count: 0 },
          ].map(({ id, label, icon: Icon, count }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={cn(
                "flex items-center gap-2 px-5 py-3.5 text-sm font-medium whitespace-nowrap border-b-2 transition-all",
                activeTab === id
                  ? "border-primary text-primary bg-primary-50/30"
                  : "border-transparent text-content-tertiary hover:text-content-secondary",
              )}
            >
              <Icon size={14} />
              {label}
              {count > 0 && (
                <span className={cn(
                  "px-1.5 py-0.5 rounded-full text-2xs font-bold",
                  activeTab === id ? "bg-primary-100 text-primary" : "bg-background-secondary text-content-tertiary",
                )}>
                  {count}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Tab content */}
        <div className="p-6">
          <AnimatePresence mode="wait">
            {activeTab === "why_eligible" && <WhyEligibleTab key="why" />}
            {activeTab === "rules"        && <RulesTab key="rules" />}
            {activeTab === "reasoning"    && <ReasoningTraceTab key="reasoning" />}
            {activeTab === "missing"      && <MissingInfoTab key="missing" />}
          </AnimatePresence>
        </div>

        {/* Footer disclaimer */}
        <div className="px-6 py-3 border-t border-border/60 bg-background/50 flex items-center gap-2">
          <Sparkles size={11} className="text-content-tertiary" />
          <p className="text-2xs text-content-tertiary">
            Generated by AI from deterministic rule evaluation. Every claim traces to a citation. Not legal advice.
          </p>
        </div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.6 }}
        className="mt-6 flex justify-center"
      >
        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={nextStep}
          className="inline-flex items-center gap-2 bg-primary text-white font-semibold px-7 py-3 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all"
        >
          Upload Sarah's documents
          <ArrowRight size={16} />
        </motion.button>
      </motion.div>
    </div>
  );
}

// ─── Tabs ────────────────────────────────────────────────────────────────────

function WhyEligibleTab() {
  const reasons = [
    "Your household income of $28,000/year for 3 people is at 108% of the Federal Poverty Level — well below the 130% SNAP threshold.",
    "You're a US citizen, meeting the citizenship requirement.",
    "Your $850 bank balance is below the $2,750 asset limit.",
  ];
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      exit={{ opacity: 0 }}
      className="space-y-3"
    >
      {reasons.map((reason, i) => (
        <motion.div
          key={i}
          variants={fadeInUp}
          className="flex items-start gap-3 p-3.5 bg-success-light/50 border border-success/20 rounded-xl"
        >
          <CheckCircle2 size={16} className="text-success mt-0.5 flex-shrink-0" />
          <p className="text-sm text-success-dark leading-relaxed">{reason}</p>
        </motion.div>
      ))}
    </motion.div>
  );
}

function RulesTab() {
  const rules = ELIGIBILITY_RESULTS[0].rulesMatched;
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      exit={{ opacity: 0 }}
      className="space-y-2"
    >
      {rules.map((rule) => (
        <motion.div
          key={rule.ruleCode}
          variants={fadeInUp}
          className="flex items-start justify-between gap-3 p-4 bg-success-light/40 border border-success/20 rounded-xl"
        >
          <div className="flex items-start gap-2.5 flex-1 min-w-0">
            <CheckCircle2 size={15} className="text-success mt-0.5 flex-shrink-0" />
            <div className="min-w-0">
              <p className="text-sm font-medium text-success-dark">{rule.description}</p>
              <div className="flex items-center gap-3 mt-1 text-2xs">
                <span className="text-success-dark/60 font-mono">{rule.citation}</span>
                <Badge variant="success" className="text-2xs">{rule.ruleCode}</Badge>
              </div>
            </div>
          </div>
          <div className="text-right flex-shrink-0">
            <p className="text-sm font-bold text-success-dark font-mono">{rule.actualValue}</p>
            <p className="text-2xs text-success-dark/60">≤ {rule.threshold}</p>
          </div>
        </motion.div>
      ))}
    </motion.div>
  );
}

function ReasoningTraceTab() {
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      exit={{ opacity: 0 }}
      className="space-y-3"
    >
      <p className="text-xs text-content-tertiary mb-4 flex items-center gap-2">
        <Brain size={12} />
        Step-by-step reasoning the AI used to arrive at this decision
      </p>
      {REASONING_TRACE.map((step, i) => (
        <motion.div
          key={step.step}
          variants={fadeInUp}
          className="flex gap-3"
        >
          <div className="flex flex-col items-center">
            <div className="w-8 h-8 rounded-full bg-primary-50 border-2 border-primary-200 flex items-center justify-center flex-shrink-0">
              <span className="text-xs font-bold text-primary">{step.step}</span>
            </div>
            {i < REASONING_TRACE.length - 1 && (
              <div className="w-0.5 flex-1 bg-border my-1 min-h-[20px]" />
            )}
          </div>
          <div className="pb-4 flex-1 min-w-0">
            <p className="text-sm font-semibold text-content-primary leading-snug">
              {step.thought}
            </p>
            <p className="text-xs text-content-secondary mt-1 leading-relaxed italic">
              "{step.evidence}"
            </p>
            <div className="mt-2 flex items-center gap-3">
              <span className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">
                {step.citation}
              </span>
              <div className="flex-1 max-w-[100px] h-1 bg-background-secondary rounded-full overflow-hidden">
                <motion.div
                  className="h-full bg-primary rounded-full"
                  initial={{ width: 0 }}
                  animate={{ width: `${step.weight * 100}%` }}
                  transition={{ delay: 0.3 + i * 0.1, duration: 0.6 }}
                />
              </div>
              <span className="text-2xs font-mono font-bold text-primary">
                {Math.round(step.weight * 100)}%
              </span>
            </div>
          </div>
        </motion.div>
      ))}
    </motion.div>
  );
}

function MissingInfoTab() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="text-center py-12"
    >
      <CheckCircle2 size={40} className="text-success mx-auto mb-3" />
      <p className="text-base font-semibold text-content-primary">Nothing missing!</p>
      <p className="text-sm text-content-tertiary mt-1">
        Sarah's profile is complete enough for high-confidence SNAP eligibility.
      </p>
    </motion.div>
  );
}
