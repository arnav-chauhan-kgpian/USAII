"use client";
import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Sparkles, ArrowRight, Play, Shield, Heart, Brain, Star, CheckCircle2,
} from "lucide-react";
import { useDemoStore } from "../story/useDemoStore";
import { staggerContainer, fadeInUp, popIn, orbit, scaleIn } from "../animations/variants";

export function IntroScene() {
  const { nextStep } = useDemoStore();

  return (
    <div className="relative min-h-[calc(100vh-3.5rem)] overflow-hidden">
      {/* Animated background */}
      <BackgroundOrbs />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24">
        <div className="grid lg:grid-cols-2 gap-12 items-center">

          {/* ── Left: Copy ─────────────────────────────────────────────── */}
          <motion.div
            variants={staggerContainer}
            initial="hidden"
            animate="visible"
            className="space-y-7"
          >
            <motion.div variants={fadeInUp} className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary-50 border border-primary-100">
              <Sparkles size={12} className="text-primary" />
              <span className="text-xs font-semibold text-primary uppercase tracking-wider">
                USAII Global AI Hackathon 2026
              </span>
            </motion.div>

            <motion.h1 variants={fadeInUp} className="text-5xl lg:text-7xl font-extrabold text-content-primary leading-[1.05] tracking-tight">
              Your <span className="gradient-text">AI Case Worker</span><br />
              for Public Benefits
            </motion.h1>

            <motion.p variants={fadeInUp} className="text-xl text-content-secondary leading-relaxed max-w-lg">
              Meet <strong>Sarah</strong>, a single mother of two in Texas.
              In the next 5 minutes, watch her discover and apply for{" "}
              <strong className="text-success-dark">$1,616/month</strong> in benefits she didn't know existed.
            </motion.p>

            {/* Sarah avatar + stats */}
            <motion.div
              variants={fadeInUp}
              className="flex items-center gap-4 p-4 rounded-2xl bg-surface border border-border shadow-card"
            >
              <div className="w-14 h-14 rounded-2xl bg-gradient-blue-teal flex items-center justify-center flex-shrink-0 shadow-primary text-white text-lg font-extrabold">
                SJ
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-content-primary">Sarah Johnson</p>
                <p className="text-xs text-content-tertiary">29 · Austin, TX · 2 children · $28k/year</p>
              </div>
              <div className="flex flex-col items-end">
                <span className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">Today</span>
                <span className="text-sm font-bold text-success-dark font-mono">→ $1,616/mo</span>
              </div>
            </motion.div>

            {/* CTAs */}
            <motion.div variants={fadeInUp} className="flex flex-col sm:flex-row gap-3">
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                onClick={nextStep}
                className="inline-flex items-center justify-center gap-2 bg-primary text-white font-semibold px-7 py-3.5 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all duration-200 group"
              >
                <Play size={16} className="ml-0.5" />
                Start the demo
                <ArrowRight size={16} className="group-hover:translate-x-1 transition-transform" />
              </motion.button>
              <Link
                href="/demo/agents"
                className="inline-flex items-center justify-center gap-2 bg-surface text-content-primary font-semibold px-6 py-3.5 rounded-2xl border border-border shadow-sm hover:bg-background transition-all"
              >
                <Brain size={16} className="text-primary" />
                See architecture
              </Link>
            </motion.div>

            {/* Trust signals */}
            <motion.div variants={fadeInUp} className="flex items-center gap-4 text-xs text-content-tertiary">
              {[
                "Multi-agent AI",
                "Hybrid retrieval",
                "Explainable",
                "Human-reviewed",
              ].map((item) => (
                <span key={item} className="flex items-center gap-1">
                  <CheckCircle2 size={12} className="text-success" />
                  {item}
                </span>
              ))}
            </motion.div>
          </motion.div>

          {/* ── Right: Visual ──────────────────────────────────────────── */}
          <motion.div
            initial={{ opacity: 0, x: 30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.6, type: "spring", stiffness: 160, damping: 22 }}
            className="relative"
          >
            <div className="relative aspect-square max-w-[480px] mx-auto">
              {/* Center glow */}
              <div className="absolute inset-0 bg-gradient-blue-teal opacity-10 blur-3xl rounded-full" />

              {/* Center AI brain */}
              <motion.div
                variants={orbit}
                animate="animate"
                className="absolute inset-0 flex items-center justify-center"
              >
                <div className="w-44 h-44 rounded-3xl bg-gradient-blue-teal flex items-center justify-center shadow-2xl">
                  <Brain size={72} className="text-white" />
                </div>
              </motion.div>

              {/* Orbiting feature cards */}
              <FloatingCard
                icon={<Sparkles size={18} className="text-primary" />}
                label="Eligibility Found"
                value="4 programs"
                position={{ top: "8%", left: "0%" }}
                delay={0.2}
              />
              <FloatingCard
                icon={<Heart size={18} className="text-secondary-600" />}
                label="AI Confidence"
                value="94%"
                position={{ top: "5%", right: "5%" }}
                delay={0.4}
              />
              <FloatingCard
                icon={<Shield size={18} className="text-success-dark" />}
                label="Verified"
                value="3 documents"
                position={{ bottom: "20%", left: "-3%" }}
                delay={0.6}
              />
              <FloatingCard
                icon={<Star size={18} className="text-warning-dark" />}
                label="Monthly value"
                value="$1,616"
                position={{ bottom: "8%", right: "0%" }}
                delay={0.8}
              />
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  );
}

// ─── Animated background ─────────────────────────────────────────────────────

function BackgroundOrbs() {
  return (
    <div className="absolute inset-0 overflow-hidden pointer-events-none">
      <div className="absolute inset-0 bg-mesh" />
      <motion.div
        animate={{ y: [0, -30, 0], x: [0, 15, 0] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-20 right-[15%] w-72 h-72 rounded-full bg-primary-100/60 blur-3xl"
      />
      <motion.div
        animate={{ y: [0, 20, 0], x: [0, -15, 0] }}
        transition={{ duration: 12, repeat: Infinity, ease: "easeInOut", delay: 2 }}
        className="absolute top-40 left-[10%] w-56 h-56 rounded-full bg-secondary-100/60 blur-3xl"
      />
      <motion.div
        animate={{ y: [0, -15, 0] }}
        transition={{ duration: 14, repeat: Infinity, ease: "easeInOut", delay: 1 }}
        className="absolute bottom-20 right-[30%] w-64 h-64 rounded-full bg-primary-50/80 blur-3xl"
      />
    </div>
  );
}

// ─── Floating card ───────────────────────────────────────────────────────────

function FloatingCard({
  icon, label, value, position, delay,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  position: React.CSSProperties;
  delay: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.6, y: 20 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ delay, type: "spring", stiffness: 250, damping: 20 }}
      className="absolute"
      style={position}
    >
      <motion.div
        animate={{ y: [0, -8, 0] }}
        transition={{ duration: 3 + delay, repeat: Infinity, ease: "easeInOut", delay }}
        className="bg-surface rounded-2xl shadow-xl border border-border/60 p-3.5 min-w-[140px]"
      >
        <div className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-xl bg-background flex items-center justify-center flex-shrink-0">
            {icon}
          </div>
          <div className="min-w-0">
            <p className="text-2xs text-content-tertiary font-medium uppercase tracking-wider">{label}</p>
            <p className="text-sm font-bold text-content-primary font-mono">{value}</p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
