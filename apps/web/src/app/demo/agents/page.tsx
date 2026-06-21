"use client";
import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowLeft, Brain, Cpu } from "lucide-react";
import { LiveAgentView } from "@/demo/trust/LiveAgentView";

export default function AgentsPage() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-sticky glass border-b border-border/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
          <Link
            href="/demo"
            className="flex items-center gap-2 text-sm text-content-secondary hover:text-content-primary transition-colors"
          >
            <ArrowLeft size={14} />
            Back to demo
          </Link>
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-gradient-blue-teal flex items-center justify-center">
              <Brain size={13} className="text-white" />
            </div>
            <span className="text-sm font-extrabold text-content-primary">Live Agent Execution</span>
          </div>
          <div className="hidden sm:flex items-center gap-1.5 text-2xs text-content-tertiary">
            <Cpu size={11} />
            LangGraph · 6 agents
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8 max-w-3xl"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gradient-blue-teal text-white mb-4">
            <Brain size={12} />
            <span className="text-2xs font-semibold uppercase tracking-widest">
              Multi-Agent Architecture · Visualization
            </span>
          </div>
          <h1 className="text-4xl lg:text-5xl font-extrabold text-content-primary leading-tight">
            Six agents. <span className="gradient-text">One trustworthy decision.</span>
          </h1>
          <p className="text-lg text-content-secondary mt-3 leading-relaxed">
            Most "AI agents" demos are a single LLM with a prompt. Ours is six purpose-built agents
            coordinated through LangGraph — each with its own job, schema, retry logic, and audit log.
          </p>
        </motion.div>

        <LiveAgentView autoplay={true} />
      </main>
    </div>
  );
}
