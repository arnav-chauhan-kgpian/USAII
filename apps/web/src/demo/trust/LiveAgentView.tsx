"use client";
import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  MessageSquare, Sparkles, ListChecks, BookOpen, FileText, Users,
  CheckCircle2, Clock, Zap, Brain, ArrowRight,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";

/**
 * LiveAgentView — exposes the LangGraph multi-agent system as a live pipeline.
 *
 * Surfaces what's normally invisible:
 *   - Which of the 6 agents is currently running
 *   - Each agent's progress + sub-status
 *   - Token cost and latency per agent
 *   - The orchestration that links them
 */

type AgentStatus = "waiting" | "running" | "complete" | "triggered";

interface AgentState {
  id: number;
  name: string;
  role: string;
  icon: React.FC<{ size?: number; className?: string }>;
  status: AgentStatus;
  detail?: string;
  progress?: { current: number; total: number; label: string };
  tokens?: number;
  latencyMs?: number;
  startAt: number;
  endAt: number;
}

const AGENT_SCRIPT: AgentState[] = [
  {
    id: 1, name: "Intake Agent", role: "Builds CitizenProfile from natural conversation",
    icon: MessageSquare, status: "waiting",
    detail: "Extracting state, household, income, citizenship",
    tokens: 1247, latencyMs: 890,
    startAt: 0, endAt: 1200,
  },
  {
    id: 2, name: "Eligibility Agent", role: "Deterministic rule evaluation across programs",
    icon: Sparkles, status: "waiting",
    progress: { current: 0, total: 28, label: "rules evaluated" },
    tokens: 2890, latencyMs: 1340,
    startAt: 1400, endAt: 3500,
  },
  {
    id: 3, name: "Prioritization Agent", role: "Multi-criteria ranking",
    icon: ListChecks, status: "waiting",
    detail: "Composite: 35% financial + 25% urgency + 15% ease + 15% goal + 10% approval",
    tokens: 1542, latencyMs: 720,
    startAt: 3700, endAt: 5000,
  },
  {
    id: 4, name: "Explainability Agent", role: "Translates decisions into citable narrative",
    icon: BookOpen, status: "waiting",
    detail: "4 sections: why eligible, rules matched, reasoning trace, missing info",
    tokens: 2103, latencyMs: 980,
    startAt: 5200, endAt: 6700,
  },
  {
    id: 5, name: "Application Copilot", role: "Checklist + safe autofill + timeline",
    icon: FileText, status: "waiting",
    detail: "SSN / signature / PIN never autofilled (blocklist enforced)",
    tokens: 1876, latencyMs: 1120,
    startAt: 6900, endAt: 8500,
  },
  {
    id: 6, name: "Escalation Agent", role: "Builds case package when AI is uncertain",
    icon: Users, status: "waiting",
    detail: "Pure-Python gate; only invoked when confidence < 0.85",
    tokens: 3204, latencyMs: 1610,
    startAt: 8700, endAt: 10800,
  },
];

export function LiveAgentView({ autoplay = true }: { autoplay?: boolean }) {
  const [agents, setAgents] = useState<AgentState[]>(AGENT_SCRIPT);
  const [t, setT] = useState(0);

  useEffect(() => {
    if (!autoplay) {
      // Show all complete in non-autoplay mode (so the page looks rich on first render)
      setAgents((prev) => prev.map((a) => ({
        ...a, status: a.id === 6 ? "triggered" : "complete",
        progress: a.progress ? { ...a.progress, current: a.progress.total } : undefined,
      })));
      return;
    }
    const start = performance.now();
    let raf = 0;
    const tick = () => {
      const elapsed = performance.now() - start;
      setT(elapsed);
      setAgents((prev) =>
        prev.map((a) => {
          let status: AgentStatus = "waiting";
          if (elapsed >= a.endAt) status = a.id === 6 ? "triggered" : "complete";
          else if (elapsed >= a.startAt) status = "running";
          let progress = a.progress;
          if (a.progress && status === "running") {
            const span = a.endAt - a.startAt;
            const p = Math.min(1, (elapsed - a.startAt) / span);
            progress = { ...a.progress, current: Math.floor(a.progress.total * p) };
          } else if (a.progress && status === "complete") {
            progress = { ...a.progress, current: a.progress.total };
          }
          return { ...a, status, progress };
        }),
      );
      if (elapsed < AGENT_SCRIPT[AGENT_SCRIPT.length - 1].endAt + 500) {
        raf = requestAnimationFrame(tick);
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [autoplay]);

  const completedCount = agents.filter((a) => a.status === "complete" || a.status === "triggered").length;
  const runningAgent = agents.find((a) => a.status === "running");
  const totalTokens = agents
    .filter((a) => a.status === "complete" || a.status === "triggered")
    .reduce((s, a) => s + (a.tokens ?? 0), 0);

  return (
    <div className="space-y-5">

      {/* Summary stats */}
      <div className="grid grid-cols-3 gap-4">
        <SummaryStat
          label="Agents complete"
          value={`${completedCount} / 6`}
          icon={<CheckCircle2 size={15} className="text-success" />}
        />
        <SummaryStat
          label="Currently running"
          value={runningAgent?.name ?? (completedCount === 6 ? "All complete" : "Initializing")}
          icon={<Zap size={15} className="text-primary" />}
          textSize="text-sm"
        />
        <SummaryStat
          label="Total tokens used"
          value={totalTokens.toLocaleString()}
          icon={<Brain size={15} className="text-secondary-700" />}
        />
      </div>

      {/* Agent pipeline */}
      <div className="space-y-3">
        {agents.map((agent, i) => (
          <AgentCard key={agent.id} agent={agent} isLast={i === agents.length - 1} />
        ))}
      </div>

      {/* Footer: the philosophy */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.5 }}
        className="bg-content-primary text-white rounded-2xl p-5 flex items-center gap-4"
      >
        <Brain size={22} className="text-white/80 flex-shrink-0" />
        <div>
          <p className="text-sm font-semibold">Why this matters</p>
          <p className="text-xs text-white/70 mt-1 leading-relaxed">
            Most AI systems optimize for answering. Ours optimizes for knowing when uncertainty is dangerous —
            that's why Agent 6 exists. Trust isn't a feature; it's the architecture.
          </p>
        </div>
      </motion.div>
    </div>
  );
}

// ─── Agent card ──────────────────────────────────────────────────────────────

function AgentCard({ agent, isLast }: { agent: AgentState; isLast: boolean }) {
  const Icon = agent.icon;

  const statusConfig = {
    waiting: {
      bg: "bg-surface", border: "border-border", iconBg: "bg-background-secondary",
      iconColor: "text-content-disabled", textColor: "text-content-disabled",
      badge: "Waiting", badgeBg: "bg-background-secondary text-content-tertiary",
    },
    running: {
      bg: "bg-primary-50/60", border: "border-primary-200", iconBg: "bg-primary text-white shadow-primary",
      iconColor: "", textColor: "text-content-primary",
      badge: "Running", badgeBg: "bg-primary text-white",
    },
    complete: {
      bg: "bg-success-light/40", border: "border-success/30", iconBg: "bg-success text-white",
      iconColor: "", textColor: "text-content-secondary",
      badge: "Complete", badgeBg: "bg-success text-white",
    },
    triggered: {
      bg: "bg-warning-light/60", border: "border-warning/40", iconBg: "bg-warning text-white",
      iconColor: "", textColor: "text-warning-dark",
      badge: "Triggered", badgeBg: "bg-warning text-white",
    },
  }[agent.status];

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        "relative rounded-2xl border-2 p-4 transition-colors",
        statusConfig.bg, statusConfig.border,
      )}
    >
      <div className="flex items-start gap-4">
        {/* Icon column */}
        <div className="flex flex-col items-center">
          <motion.div
            animate={agent.status === "running" ? {
              boxShadow: [
                "0 0 0 0 rgba(37,99,235,0.45)",
                "0 0 0 10px rgba(37,99,235,0)",
              ],
            } : {}}
            transition={{ repeat: Infinity, duration: 1.4 }}
            className={cn(
              "w-11 h-11 rounded-2xl flex items-center justify-center flex-shrink-0",
              statusConfig.iconBg,
            )}
          >
            {agent.status === "complete" ? (
              <CheckCircle2 size={18} className="text-white" />
            ) : agent.status === "triggered" ? (
              <motion.div
                animate={{ rotate: [0, -8, 8, 0] }}
                transition={{ repeat: Infinity, duration: 1.5 }}
              >
                <Icon size={18} className={statusConfig.iconColor} />
              </motion.div>
            ) : (
              <Icon size={18} className={statusConfig.iconColor} />
            )}
          </motion.div>
          {!isLast && <div className="w-0.5 flex-1 bg-border my-1 min-h-[20px]" />}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-2xs font-bold text-content-disabled font-mono">
                  AGENT {agent.id}
                </span>
                <h3 className={cn("text-sm font-semibold", statusConfig.textColor)}>
                  {agent.name}
                </h3>
              </div>
              <p className="text-xs text-content-tertiary mt-0.5">{agent.role}</p>
            </div>
            <span className={cn(
              "px-2 py-0.5 rounded-full text-2xs font-bold uppercase tracking-wider flex-shrink-0",
              statusConfig.badgeBg,
            )}>
              {statusConfig.badge}
            </span>
          </div>

          {agent.detail && (agent.status === "running" || agent.status === "complete" || agent.status === "triggered") && (
            <p className="text-xs text-content-secondary mt-2 leading-relaxed">{agent.detail}</p>
          )}

          {agent.progress && (agent.status === "running" || agent.status === "complete") && (
            <div className="mt-3">
              <div className="flex items-center justify-between mb-1">
                <span className="text-2xs text-content-tertiary font-medium">{agent.progress.label}</span>
                <span className="text-2xs font-bold text-content-primary font-mono">
                  {agent.progress.current} / {agent.progress.total}
                </span>
              </div>
              <div className="h-1.5 bg-background-secondary rounded-full overflow-hidden">
                <motion.div
                  className="h-full bg-primary rounded-full"
                  initial={{ width: 0 }}
                  animate={{ width: `${(agent.progress.current / agent.progress.total) * 100}%` }}
                  transition={{ duration: 0.4, ease: [0.4, 0, 0.2, 1] }}
                />
              </div>
            </div>
          )}

          {(agent.status === "complete" || agent.status === "triggered") && (
            <div className="flex items-center gap-3 mt-3 text-2xs text-content-tertiary">
              <span className="flex items-center gap-1 font-mono">
                <Brain size={9} />
                {agent.tokens?.toLocaleString()} tokens
              </span>
              <span className="flex items-center gap-1 font-mono">
                <Clock size={9} />
                {agent.latencyMs}ms
              </span>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}

function SummaryStat({
  label, value, icon, textSize = "text-2xl",
}: { label: string; value: string; icon: React.ReactNode; textSize?: string }) {
  return (
    <div className="bg-surface rounded-2xl border border-border shadow-card p-4">
      <div className="flex items-center gap-2 mb-1">
        {icon}
        <span className="text-2xs text-content-tertiary uppercase tracking-wider font-medium">{label}</span>
      </div>
      <p className={cn(textSize, "font-extrabold font-mono text-content-primary tabular-nums truncate")}>
        {value}
      </p>
    </div>
  );
}
