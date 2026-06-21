"use client";
import React from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Sparkles, MessageSquare, Award, BookOpen, FolderOpen, Users, PartyPopper,
  ChevronLeft, ChevronRight, Shield, RotateCcw, Gauge,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { DEMO_STEPS, DemoStep, useDemoStore } from "../story/useDemoStore";
import { setDemoSpeed } from "../mock_api/mock_client";
import { pageTransition } from "../animations/variants";

const ICON_MAP = {
  Sparkles, MessageSquare, Award, BookOpen, FolderOpen, Users, PartyPopper,
} as Record<string, React.FC<{ size?: number; className?: string }>>;

export function DemoFrame({ children }: { children: React.ReactNode }) {
  const { currentStep, goToStep, nextStep, prevStep, reset, speed, setSpeed } = useDemoStore();
  const currentIdx = DEMO_STEPS.findIndex((s) => s.id === currentStep);

  const handleSpeedChange = (s: number) => {
    setSpeed(s);
    setDemoSpeed(s);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Top control bar */}
      <motion.header
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        className="sticky top-0 z-sticky glass border-b border-border/60"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
          {/* Logo + demo badge */}
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-gradient-blue-teal flex items-center justify-center shadow-primary">
              <Shield size={13} className="text-white" />
            </div>
            <span className="text-sm font-extrabold text-content-primary">Sentinel</span>
            <span className="hidden sm:inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-primary-50 border border-primary-100 text-2xs font-semibold text-primary uppercase tracking-wider">
              <Sparkles size={9} />
              Demo
            </span>
          </div>

          {/* Step pills */}
          <div className="hidden md:flex items-center gap-1">
            {DEMO_STEPS.map((step, i) => {
              const Icon = ICON_MAP[step.icon];
              const isActive = step.id === currentStep;
              const isVisited = i <= currentIdx;
              return (
                <button
                  key={step.id}
                  onClick={() => goToStep(step.id)}
                  className={cn(
                    "relative flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all",
                    isActive
                      ? "bg-primary text-white shadow-primary"
                      : isVisited
                      ? "text-content-primary hover:bg-background"
                      : "text-content-tertiary hover:text-content-secondary",
                  )}
                >
                  <Icon size={11} />
                  <span className="hidden lg:inline">{step.label}</span>
                  <span className="lg:hidden font-mono">{i + 1}</span>
                </button>
              );
            })}
          </div>

          {/* Controls */}
          <div className="flex items-center gap-1.5">
            {/* Speed */}
            <div className="hidden md:flex items-center gap-1 px-2 py-1 rounded-lg bg-background border border-border">
              <Gauge size={11} className="text-content-tertiary" />
              <select
                value={speed}
                onChange={(e) => handleSpeedChange(Number(e.target.value))}
                className="bg-transparent text-2xs font-semibold text-content-primary outline-none cursor-pointer"
                aria-label="Demo speed"
              >
                <option value={0.5}>0.5×</option>
                <option value={1}>1×</option>
                <option value={1.5}>1.5×</option>
                <option value={2}>2×</option>
                <option value={3}>3×</option>
              </select>
            </div>
            <button
              onClick={reset}
              className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-background transition-colors"
              aria-label="Restart demo"
            >
              <RotateCcw size={13} />
            </button>
            <button
              onClick={prevStep}
              disabled={currentIdx === 0}
              className="p-1.5 rounded-lg text-content-tertiary hover:text-content-primary hover:bg-background transition-colors disabled:opacity-30"
              aria-label="Previous step"
            >
              <ChevronLeft size={15} />
            </button>
            <button
              onClick={nextStep}
              disabled={currentIdx === DEMO_STEPS.length - 1}
              className="px-3 py-1.5 rounded-lg bg-primary text-white text-xs font-semibold hover:bg-primary-700 shadow-primary transition-colors disabled:opacity-30 flex items-center gap-1"
            >
              Next
              <ChevronRight size={13} />
            </button>
          </div>
        </div>

        {/* Progress bar */}
        <div className="h-0.5 bg-border/60">
          <motion.div
            className="h-full bg-gradient-blue-teal"
            initial={{ width: 0 }}
            animate={{ width: `${((currentIdx + 1) / DEMO_STEPS.length) * 100}%` }}
            transition={{ type: "spring", stiffness: 120, damping: 25 }}
          />
        </div>
      </motion.header>

      {/* Step content */}
      <AnimatePresence mode="wait">
        <motion.main
          key={currentStep}
          variants={pageTransition}
          initial="initial"
          animate="animate"
          exit="exit"
          className="min-h-[calc(100vh-3.5rem)]"
        >
          {children}
        </motion.main>
      </AnimatePresence>
    </div>
  );
}
