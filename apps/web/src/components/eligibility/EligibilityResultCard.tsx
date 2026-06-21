"use client";
import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  CheckCircle2,
  XCircle,
  ChevronDown,
  ChevronUp,
  AlertTriangle,
  ArrowRight,
  Info,
  DollarSign,
  FileText,
  Clock,
} from "lucide-react";
import { cn, formatCurrency, formatConfidence, getConfidenceBg } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter, ConfidenceRing } from "@sentinel/ui/components/ConfidenceMeter";
import { staggerContainer, staggerItem } from "@/lib/animations";

interface EligibilityRule {
  ruleCode: string;
  description: string;
  passed: boolean;
  actualValue: string;
  threshold: string;
  isHardRequirement: boolean;
  citation?: string;
}

interface EligibilityResultCardProps {
  programCode: string;
  programName: string;
  agency: string;
  eligible: boolean;
  confidence: number;
  reasoning: string;
  rulesApplied: EligibilityRule[];
  missingInfo: string[];
  estimatedMonthlyBenefit?: number;
  requiredDocuments?: string[];
  applicationUrl?: string;
  onApply?: () => void;
  variant?: "full" | "compact";
}

export function EligibilityResultCard({
  programCode,
  programName,
  agency,
  eligible,
  confidence,
  reasoning,
  rulesApplied,
  missingInfo,
  estimatedMonthlyBenefit,
  requiredDocuments = [],
  onApply,
  variant = "full",
}: EligibilityResultCardProps) {
  const [expanded, setExpanded] = useState(false);
  const passedRules = rulesApplied.filter((r) => r.passed);
  const failedRules = rulesApplied.filter((r) => !r.passed);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ type: "spring", stiffness: 300, damping: 26 }}
      className={cn(
        "bg-surface rounded-2xl border overflow-hidden shadow-card",
        eligible ? "border-success/30" : missingInfo.length > 0 ? "border-warning/40" : "border-error/30"
      )}
    >
      {/* Status bar */}
      <div
        className={cn(
          "h-1.5 w-full",
          eligible ? "bg-success" : missingInfo.length > 0 ? "bg-warning" : "bg-error"
        )}
      >
        <motion.div
          className="h-full"
          initial={{ width: 0 }}
          animate={{ width: `${confidence * 100}%` }}
          transition={{ duration: 0.9, ease: [0.4, 0, 0.2, 1], delay: 0.2 }}
          style={{
            background: eligible
              ? "linear-gradient(90deg, #22C55E, #16A34A)"
              : missingInfo.length > 0
              ? "linear-gradient(90deg, #F59E0B, #D97706)"
              : "linear-gradient(90deg, #EF4444, #DC2626)",
          }}
        />
      </div>

      <div className="p-5">
        {/* Header row */}
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            {/* Status icon */}
            <div
              className={cn(
                "w-10 h-10 rounded-2xl flex items-center justify-center flex-shrink-0 mt-0.5",
                eligible ? "bg-success-light" : missingInfo.length > 0 ? "bg-warning-light" : "bg-error-light"
              )}
            >
              {eligible ? (
                <CheckCircle2 size={20} className="text-success-dark" />
              ) : missingInfo.length > 0 ? (
                <AlertTriangle size={20} className="text-warning-dark" />
              ) : (
                <XCircle size={20} className="text-error-dark" />
              )}
            </div>

            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-base font-semibold text-content-primary">{programName}</h3>
                <Badge
                  variant={eligible ? "success" : missingInfo.length > 0 ? "warning" : "error"}
                  dot
                >
                  {eligible ? "Likely eligible" : missingInfo.length > 0 ? "More info needed" : "Not eligible"}
                </Badge>
              </div>
              <p className="text-xs text-content-tertiary mt-0.5">{agency}</p>
            </div>
          </div>

          {/* Confidence ring */}
          <div className="flex flex-col items-center gap-1 flex-shrink-0">
            <ConfidenceRing score={confidence} size={56} strokeWidth={5} />
            <span className="text-2xs text-content-tertiary">AI Confidence</span>
          </div>
        </div>

        {/* Estimated benefit */}
        {eligible && estimatedMonthlyBenefit && (
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.3 }}
            className="mt-4 flex items-center gap-3 bg-success-light/60 border border-success/20 rounded-xl px-4 py-3"
          >
            <DollarSign size={18} className="text-success-dark flex-shrink-0" />
            <div>
              <p className="text-xs text-success-dark/70 font-medium">Estimated monthly benefit</p>
              <p className="text-xl font-extrabold text-success-dark font-mono">
                {formatCurrency(estimatedMonthlyBenefit)}
                <span className="text-sm font-medium">/month</span>
              </p>
            </div>
          </motion.div>
        )}

        {/* AI Reasoning */}
        <div className="mt-4 p-3.5 bg-background rounded-xl border border-border/60">
          <p className="text-xs font-semibold text-content-tertiary uppercase tracking-wide mb-1.5">
            AI Reasoning
          </p>
          <p className="text-sm text-content-secondary leading-relaxed">{reasoning}</p>
        </div>

        {/* Missing info warning */}
        {missingInfo.length > 0 && (
          <div className="mt-3 p-3.5 bg-warning-light/60 border border-warning/20 rounded-xl">
            <p className="text-xs font-semibold text-warning-dark mb-2 flex items-center gap-1.5">
              <AlertTriangle size={12} />
              Missing information
            </p>
            <ul className="space-y-1">
              {missingInfo.map((item, i) => (
                <li key={i} className="text-sm text-warning-dark flex items-start gap-2">
                  <span className="w-1 h-1 rounded-full bg-warning-dark mt-2 flex-shrink-0" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Expandable rules detail */}
        <AnimatePresence>
          {expanded && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
              className="overflow-hidden"
            >
              <div className="mt-4 space-y-3">
                {/* Passed rules */}
                {passedRules.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-success-dark mb-2 flex items-center gap-1.5">
                      <CheckCircle2 size={12} />
                      Rules matched ({passedRules.length})
                    </p>
                    <div className="space-y-1.5">
                      {passedRules.map((rule) => (
                        <RuleRow key={rule.ruleCode} rule={rule} />
                      ))}
                    </div>
                  </div>
                )}

                {/* Failed rules */}
                {failedRules.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-error-dark mb-2 flex items-center gap-1.5">
                      <XCircle size={12} />
                      Rules not met ({failedRules.length})
                    </p>
                    <div className="space-y-1.5">
                      {failedRules.map((rule) => (
                        <RuleRow key={rule.ruleCode} rule={rule} />
                      ))}
                    </div>
                  </div>
                )}

                {/* Documents needed */}
                {requiredDocuments.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold text-content-secondary mb-2 flex items-center gap-1.5">
                      <FileText size={12} />
                      Documents you'll need
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {requiredDocuments.map((doc) => (
                        <span
                          key={doc}
                          className="text-xs px-2.5 py-1 bg-background border border-border rounded-lg text-content-secondary"
                        >
                          {doc}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Footer actions */}
        <div className="mt-4 flex items-center gap-3">
          {eligible && (
            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              onClick={onApply ?? (() => { window.location.href = "/applications"; })}
              className="flex-1 flex items-center justify-center gap-2 bg-primary text-white text-sm font-semibold px-4 py-2.5 rounded-xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all duration-200"
            >
              Apply Now
              <ArrowRight size={15} />
            </motion.button>
          )}

          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1.5 text-sm text-content-secondary hover:text-content-primary transition-colors px-3 py-2.5 rounded-xl hover:bg-background border border-transparent hover:border-border"
          >
            <Info size={14} />
            {expanded ? "Less detail" : "Why eligible?"}
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>
      </div>
    </motion.div>
  );
}

function RuleRow({ rule }: { rule: EligibilityRule }) {
  return (
    <div
      className={cn(
        "flex items-start justify-between gap-3 px-3 py-2.5 rounded-xl text-xs",
        rule.passed ? "bg-success-light/60" : "bg-error-light/60"
      )}
    >
      <div className="flex items-start gap-2">
        {rule.passed
          ? <CheckCircle2 size={12} className="text-success mt-0.5 flex-shrink-0" />
          : <XCircle size={12} className="text-error mt-0.5 flex-shrink-0" />
        }
        <div>
          <p className={cn("font-medium", rule.passed ? "text-success-dark" : "text-error-dark")}>
            {rule.description}
          </p>
          {rule.citation && (
            <p className="text-content-tertiary mt-0.5">{rule.citation}</p>
          )}
        </div>
      </div>
      <div className="text-right flex-shrink-0">
        <p className={cn("font-semibold font-mono", rule.passed ? "text-success-dark" : "text-error-dark")}>
          {rule.actualValue}
        </p>
        <p className="text-content-tertiary">≤ {rule.threshold}</p>
      </div>
    </div>
  );
}
