"use client";
import React, { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  Brain,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  BookOpen,
  Zap,
  GitBranch,
  Info,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";
import { staggerContainer, staggerItem } from "@/lib/animations";

interface ReasoningStep {
  step: number;
  thought: string;
  evidence: string;
  weight: number;
}

interface ExplainabilityPanelProps {
  programName: string;
  eligible: boolean;
  confidence: number;
  qualifyingReasons: string[];
  disqualifyingReasons: string[];
  missingInformation: string[];
  aiReasoningTrace: ReasoningStep[];
  rulesMatched: Array<{ code: string; description: string; citation: string }>;
  rulesFailed: Array<{ code: string; description: string; citation: string }>;
}

export function ExplainabilityPanel({
  programName,
  eligible,
  confidence,
  qualifyingReasons,
  disqualifyingReasons,
  missingInformation,
  aiReasoningTrace,
  rulesMatched,
  rulesFailed,
}: ExplainabilityPanelProps) {
  const [activeSection, setActiveSection] = useState<string>("qualifying");
  const [traceExpanded, setTraceExpanded] = useState(false);

  const sections = [
    { id: "qualifying",     label: "Why I qualify",         count: qualifyingReasons.length,      icon: <CheckCircle2 size={14} />, color: "success" },
    { id: "rules_matched",  label: "Rules matched",         count: rulesMatched.length,            icon: <CheckCircle2 size={14} />, color: "success" },
    { id: "rules_failed",   label: "Rules not met",         count: rulesFailed.length,             icon: <XCircle size={14} />,      color: "error" },
    { id: "missing",        label: "Missing info",          count: missingInformation.length,      icon: <AlertTriangle size={14} />,color: "warning" },
    { id: "trace",          label: "AI reasoning trace",    count: aiReasoningTrace.length,        icon: <Brain size={14} />,        color: "primary" },
  ];

  return (
    <div className="bg-surface rounded-2xl border border-border shadow-card overflow-hidden">
      {/* Header */}
      <div className="px-5 py-4 border-b border-border/60 flex items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-content-primary">Explainability</h3>
          <p className="text-xs text-content-tertiary mt-0.5">{programName} · AI Decision Breakdown</p>
        </div>
        <div className="flex items-center gap-3">
          <ConfidenceMeter score={confidence} size="sm" showLabel={false} className="w-24" />
          <Badge variant={eligible ? "success" : "error"} dot>
            {eligible ? "Eligible" : "Ineligible"}
          </Badge>
        </div>
      </div>

      {/* Section tabs */}
      <div className="flex border-b border-border/60 overflow-x-auto no-scrollbar">
        {sections.map((section) => {
          const colorMap: Record<string, string> = {
            success: "text-success-dark border-success",
            error:   "text-error-dark border-error",
            warning: "text-warning-dark border-warning",
            primary: "text-primary border-primary",
          };
          const isActive = activeSection === section.id;
          return (
            <button
              key={section.id}
              onClick={() => setActiveSection(section.id)}
              className={cn(
                "flex items-center gap-1.5 px-4 py-3 text-xs font-medium whitespace-nowrap border-b-2 transition-all flex-shrink-0",
                isActive
                  ? `${colorMap[section.color]} bg-background/50`
                  : "border-transparent text-content-tertiary hover:text-content-secondary hover:bg-background/30"
              )}
            >
              <span className={isActive ? colorMap[section.color].split(" ")[0] : ""}>
                {section.icon}
              </span>
              {section.label}
              {section.count > 0 && (
                <span className={cn(
                  "px-1.5 py-0.5 rounded-full text-2xs font-bold",
                  isActive ? `bg-current/10 text-current` : "bg-background-secondary text-content-tertiary"
                )}>
                  {section.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Content */}
      <div className="p-5">
        <AnimatePresence mode="wait">

          {activeSection === "qualifying" && (
            <motion.div
              key="qualifying"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              variants={staggerContainer}
              className="space-y-3"
            >
              <p className="text-xs text-content-tertiary">
                These factors support your eligibility for {programName}:
              </p>
              {qualifyingReasons.map((reason, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.06 }}
                  className="flex items-start gap-3 p-3.5 bg-success-light/50 border border-success/20 rounded-xl"
                >
                  <CheckCircle2 size={14} className="text-success mt-0.5 flex-shrink-0" />
                  <p className="text-sm text-success-dark leading-relaxed">{reason}</p>
                </motion.div>
              ))}
            </motion.div>
          )}

          {activeSection === "rules_matched" && (
            <motion.div
              key="rules_matched"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="space-y-2"
            >
              {rulesMatched.map((rule, i) => (
                <motion.div
                  key={rule.code}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.05 }}
                  className="flex items-start justify-between gap-3 p-3.5 bg-success-light/40 border border-success/20 rounded-xl"
                >
                  <div className="flex items-start gap-2.5">
                    <CheckCircle2 size={14} className="text-success mt-0.5 flex-shrink-0" />
                    <div>
                      <p className="text-sm font-medium text-success-dark">{rule.description}</p>
                      <p className="text-2xs text-success-dark/60 font-mono mt-0.5">{rule.citation}</p>
                    </div>
                  </div>
                </motion.div>
              ))}
            </motion.div>
          )}

          {activeSection === "rules_failed" && (
            <motion.div
              key="rules_failed"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="space-y-2"
            >
              {rulesFailed.length === 0 ? (
                <div className="text-center py-8">
                  <CheckCircle2 size={32} className="text-success mx-auto mb-2" />
                  <p className="text-sm text-content-secondary">All checked rules passed!</p>
                </div>
              ) : (
                rulesFailed.map((rule, i) => (
                  <motion.div
                    key={rule.code}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-start gap-2.5 p-3.5 bg-error-light/40 border border-error/20 rounded-xl"
                  >
                    <XCircle size={14} className="text-error mt-0.5 flex-shrink-0" />
                    <div>
                      <p className="text-sm font-medium text-error-dark">{rule.description}</p>
                      <p className="text-2xs text-error-dark/60 font-mono mt-0.5">{rule.citation}</p>
                    </div>
                  </motion.div>
                ))
              )}
            </motion.div>
          )}

          {activeSection === "missing" && (
            <motion.div
              key="missing"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="space-y-3"
            >
              {missingInformation.length === 0 ? (
                <div className="text-center py-8">
                  <CheckCircle2 size={32} className="text-success mx-auto mb-2" />
                  <p className="text-sm text-content-secondary">No missing information!</p>
                </div>
              ) : (
                <>
                  <p className="text-xs text-content-tertiary">
                    Providing this information may improve your eligibility determination:
                  </p>
                  {missingInformation.map((item, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.06 }}
                      className="flex items-start gap-3 p-3.5 bg-warning-light/50 border border-warning/20 rounded-xl"
                    >
                      <AlertTriangle size={14} className="text-warning-dark mt-0.5 flex-shrink-0" />
                      <div className="flex-1">
                        <p className="text-sm text-warning-dark leading-relaxed">{item}</p>
                        <Link href="/conversation" className="inline-block text-xs text-primary font-medium mt-1.5 hover:text-primary-700 transition-colors">
                          Provide this information →
                        </Link>
                      </div>
                    </motion.div>
                  ))}
                </>
              )}
            </motion.div>
          )}

          {activeSection === "trace" && (
            <motion.div
              key="trace"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              className="space-y-3"
            >
              <div className="flex items-center gap-2 mb-1">
                <GitBranch size={13} className="text-content-tertiary" />
                <p className="text-xs text-content-tertiary font-medium">
                  Step-by-step AI reasoning trace
                </p>
              </div>

              <div className="space-y-2">
                {aiReasoningTrace.map((step, i) => (
                  <motion.div
                    key={step.step}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.07 }}
                    className="flex gap-3"
                  >
                    <div className="flex flex-col items-center">
                      <div className="w-7 h-7 rounded-full bg-primary-50 border border-primary-200 flex items-center justify-center flex-shrink-0">
                        <span className="text-2xs font-bold text-primary">{step.step}</span>
                      </div>
                      {i < aiReasoningTrace.length - 1 && (
                        <div className="w-0.5 flex-1 bg-border my-1 min-h-[12px]" />
                      )}
                    </div>
                    <div className="pb-3 flex-1">
                      <p className="text-sm font-medium text-content-primary leading-snug">
                        {step.thought}
                      </p>
                      <p className="text-xs text-content-secondary mt-1 leading-relaxed italic">
                        "{step.evidence}"
                      </p>
                      <div className="mt-1.5 flex items-center gap-2">
                        <span className="text-2xs text-content-tertiary">Confidence weight:</span>
                        <div className="flex-1 max-w-[80px] h-1 bg-background-secondary rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary rounded-full"
                            style={{ width: `${step.weight * 100}%` }}
                          />
                        </div>
                        <span className="text-2xs font-mono text-primary">
                          {Math.round(step.weight * 100)}%
                        </span>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}

        </AnimatePresence>
      </div>

      {/* Footer */}
      <div className="px-5 py-3 border-t border-border/60 bg-background/30 flex items-center gap-2">
        <Info size={12} className="text-content-tertiary" />
        <p className="text-2xs text-content-tertiary">
          This explanation is generated by AI and traces to specific eligibility regulations. Not legal advice.
        </p>
      </div>
    </div>
  );
}
