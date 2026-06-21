"use client";
import React, { useEffect } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  PartyPopper, Award, Heart, Users, Home, CheckCircle2, ArrowRight,
  Sparkles, DollarSign, Calendar, TrendingUp, RotateCcw,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { ELIGIBILITY_RESULTS, TOTAL_MONTHLY_BENEFITS } from "../seed";
import { useDemoStore } from "../story/useDemoStore";
import { CountUp } from "../animations/CountUp";
import { Confetti } from "../animations/Confetti";
import { staggerContainer, fadeInUp, popIn, scaleIn } from "../animations/variants";

const PROGRAM_ICONS: Record<string, React.FC<{ size?: number; className?: string }>> = {
  SNAP: Award, MEDICAID: Heart, CCDF: Users, SECTION8: Home,
};

const PROGRAM_COLORS: Record<string, string> = {
  SNAP:     "from-success/20 to-success/5 border-success/30",
  MEDICAID: "from-primary/20 to-primary/5 border-primary/30",
  CCDF:     "from-secondary/20 to-secondary/5 border-secondary/30",
  SECTION8: "from-warning/20 to-warning/5 border-warning/30",
};

export function CelebrationScene() {
  const { confettiPlayed, setConfettiPlayed, reset } = useDemoStore();

  useEffect(() => {
    if (!confettiPlayed) {
      setConfettiPlayed(true);
    }
  }, []);

  return (
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <Confetti run={confettiPlayed} pieces={80} />

      {/* Hero headline */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center mb-10"
      >
        <motion.div
          initial={{ scale: 0, rotate: -180 }}
          animate={{ scale: 1, rotate: 0 }}
          transition={{ type: "spring", stiffness: 200, damping: 18, delay: 0.2 }}
          className="inline-flex items-center justify-center w-20 h-20 rounded-3xl bg-gradient-to-br from-success to-success-dark shadow-2xl mb-5"
        >
          <PartyPopper size={36} className="text-white" />
        </motion.div>

        <motion.h1
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="text-5xl lg:text-6xl font-extrabold text-content-primary leading-tight"
        >
          Sarah is <span className="gradient-text">approved</span>.
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.55 }}
          className="text-xl text-content-secondary mt-4"
        >
          All 4 benefits approved · <strong className="text-success-dark">8 minutes</strong> from chat to approval
        </motion.p>
      </motion.div>

      {/* The big number */}
      <motion.div
        initial={{ opacity: 0, scale: 0.92, y: 30 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ delay: 0.65, type: "spring", stiffness: 180, damping: 22 }}
        className="relative bg-gradient-to-br from-primary-600 via-primary-500 to-secondary-500 rounded-3xl p-10 text-white text-center overflow-hidden shadow-primary-lg mb-10"
      >
        <div className="absolute inset-0 bg-gradient-to-br from-white/15 to-transparent" />
        <div className="absolute -top-12 -left-12 w-64 h-64 rounded-full bg-white/10 blur-3xl" />
        <div className="absolute -bottom-12 -right-12 w-64 h-64 rounded-full bg-secondary-300/30 blur-3xl" />

        <div className="relative">
          <p className="text-blue-100 text-sm font-medium uppercase tracking-widest mb-2">
            Estimated Monthly Assistance
          </p>
          <p className="text-7xl lg:text-8xl font-extrabold font-mono leading-none">
            <CountUp to={TOTAL_MONTHLY_BENEFITS} prefix="$" duration={1.8} />
            <span className="text-3xl font-bold text-blue-100">/mo</span>
          </p>
          <div className="flex flex-wrap items-center justify-center gap-5 mt-6">
            <div className="flex items-center gap-2 text-blue-100">
              <TrendingUp size={16} />
              <span className="text-sm font-semibold">
                ${(TOTAL_MONTHLY_BENEFITS * 12).toLocaleString()}/year
              </span>
            </div>
            <span className="text-blue-300">·</span>
            <div className="flex items-center gap-2 text-blue-100">
              <Heart size={16} />
              <span className="text-sm font-semibold">Free healthcare for kids</span>
            </div>
            <span className="text-blue-300">·</span>
            <div className="flex items-center gap-2 text-blue-100">
              <Home size={16} />
              <span className="text-sm font-semibold">Section 8 waitlist</span>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Benefit summary tiles */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-10"
      >
        {ELIGIBILITY_RESULTS.map((result) => {
          const Icon = PROGRAM_ICONS[result.programCode] ?? Award;
          return (
            <motion.div
              key={result.programCode}
              variants={popIn}
              whileHover={{ y: -4, scale: 1.02 }}
              className={cn(
                "relative bg-gradient-to-br rounded-2xl p-5 border shadow-card overflow-hidden",
                PROGRAM_COLORS[result.programCode],
              )}
            >
              <div className="absolute top-3 right-3">
                <div className="w-7 h-7 rounded-full bg-success flex items-center justify-center shadow-md">
                  <CheckCircle2 size={14} className="text-white" />
                </div>
              </div>
              <div className="mb-3">
                <Icon size={26} className="text-content-primary" />
              </div>
              <p className="text-base font-bold text-content-primary">{result.programCode}</p>
              <p className="text-xs text-content-secondary mt-0.5 line-clamp-1">{result.programName}</p>
              <div className="mt-3 pt-3 border-t border-content-primary/10">
                <p className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">
                  Monthly value
                </p>
                <p className="text-xl font-extrabold text-success-dark font-mono mt-0.5">
                  {result.benefitDisplay}
                </p>
              </div>
            </motion.div>
          );
        })}
      </motion.div>

      {/* Timeline */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.9 }}
        className="bg-surface rounded-3xl border border-border shadow-card p-6 mb-8"
      >
        <h3 className="text-base font-semibold text-content-primary mb-1">What happens next for Sarah</h3>
        <p className="text-sm text-content-tertiary mb-5">
          Her timeline — generated automatically by the AI based on each program's processing time.
        </p>
        <div className="space-y-0">
          {[
            { title: "Today", desc: "SNAP application auto-submitted; CCDF and Medicaid applications drafted.", status: "active" },
            { title: "1-2 days", desc: "Pell Grant FAFSA opens; SNAP application reviewed by Texas HHSC.", status: "pending" },
            { title: "Week 1", desc: "First SNAP benefits ($740) load to EBT card.", status: "pending" },
            { title: "Month 1", desc: "Medicaid + CHIP cards arrive for Emma and Lucas.", status: "pending" },
            { title: "Month 1-2", desc: "CCDF child care subsidy ($876/mo) starts.", status: "pending" },
            { title: "Ongoing", desc: "Renewal reminders fire 60, 30, 14, 7 days before deadlines.", status: "pending" },
          ].map((item, i, all) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 1.0 + i * 0.08 }}
              className="flex gap-4"
            >
              <div className="flex flex-col items-center">
                <div className={cn(
                  "w-3 h-3 rounded-full flex-shrink-0 mt-1.5",
                  item.status === "active" ? "bg-primary ring-4 ring-primary-100" : "bg-border",
                )} />
                {i < all.length - 1 && <div className="w-0.5 flex-1 bg-border my-1 min-h-[24px]" />}
              </div>
              <div className="pb-3 flex-1">
                <p className={cn(
                  "text-sm font-semibold",
                  item.status === "active" ? "text-content-primary" : "text-content-secondary",
                )}>
                  {item.title}
                </p>
                <p className="text-xs text-content-tertiary mt-0.5 leading-relaxed">{item.desc}</p>
              </div>
            </motion.div>
          ))}
        </div>
      </motion.div>

      {/* What just happened */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 1.4 }}
        className="bg-content-primary text-white rounded-3xl p-7 mb-6"
      >
        <p className="text-2xs font-bold text-content-tertiary uppercase tracking-widest mb-3">
          What just happened
        </p>
        <h3 className="text-2xl font-extrabold mb-3">
          A multi-agent AI just navigated 28 eligibility rules across 4 programs.
        </h3>
        <p className="text-sm text-white/70 leading-relaxed max-w-3xl">
          6 agents (Intake → Eligibility → Prioritization → Explainability → Application Copilot → Escalation)
          coordinated through a LangGraph orchestrator. Every decision is auditable, cited to a specific
          regulation, and—when uncertain—escalated to a human reviewer with a complete case package.
          The AI never pretends certainty.
        </p>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6">
          {[
            { label: "AI Agents", value: "6" },
            { label: "Rules evaluated", value: "28" },
            { label: "Citations", value: "12" },
            { label: "Audit events", value: "47" },
          ].map((stat) => (
            <div key={stat.label}>
              <p className="text-2xl font-extrabold font-mono">{stat.value}</p>
              <p className="text-2xs text-white/60 uppercase tracking-wider">{stat.label}</p>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Replay CTA */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.7 }}
        className="flex flex-col sm:flex-row items-center justify-center gap-3"
      >
        <button
          onClick={reset}
          className="inline-flex items-center gap-2 bg-surface text-content-primary font-semibold px-6 py-3 rounded-2xl border border-border shadow-sm hover:bg-background transition-all"
        >
          <RotateCcw size={15} />
          Replay the demo
        </button>
        <Link
          href="/"
          className="inline-flex items-center gap-2 bg-primary text-white font-semibold px-6 py-3 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all"
        >
          Try it for yourself
          <ArrowRight size={15} />
        </Link>
      </motion.div>
    </div>
  );
}
