"use client";
import { motion } from "framer-motion";
import { cn, formatConfidence, getConfidenceLevel } from "../lib/utils";

interface ConfidenceMeterProps {
  score: number;             // 0.0 – 1.0
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
  showPercent?: boolean;
  className?: string;
}

const barColors = {
  high:   "bg-success",
  medium: "bg-warning",
  low:    "bg-error",
};

const textColors = {
  high:   "text-success-dark",
  medium: "text-warning-dark",
  low:    "text-error-dark",
};

const bgColors = {
  high:   "bg-success-light",
  medium: "bg-warning-light",
  low:    "bg-error-light",
};

const labels = {
  high:   "High confidence",
  medium: "Needs review",
  low:    "Human review required",
};

const heightStyles = {
  sm: "h-1.5",
  md: "h-2",
  lg: "h-3",
};

export function ConfidenceMeter({
  score,
  size = "md",
  showLabel = true,
  showPercent = true,
  className,
}: ConfidenceMeterProps) {
  const level = getConfidenceLevel(score);

  return (
    <div className={cn("space-y-1.5", className)}>
      {(showLabel || showPercent) && (
        <div className="flex items-center justify-between">
          {showLabel && (
            <span className={cn("text-xs font-medium", textColors[level])}>
              {labels[level]}
            </span>
          )}
          {showPercent && (
            <span className={cn("text-xs font-bold font-mono tabular-nums", textColors[level])}>
              {formatConfidence(score)}
            </span>
          )}
        </div>
      )}
      <div className={cn("w-full rounded-full overflow-hidden", bgColors[level], heightStyles[size])}>
        <motion.div
          className={cn("h-full rounded-full", barColors[level])}
          initial={{ width: 0 }}
          animate={{ width: `${score * 100}%` }}
          transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1], delay: 0.2 }}
        />
      </div>
    </div>
  );
}

// ─── Circular version ────────────────────────────────────────────────────────

interface ConfidenceRingProps {
  score: number;
  size?: number;
  strokeWidth?: number;
  className?: string;
}

export function ConfidenceRing({
  score,
  size = 64,
  strokeWidth = 6,
  className,
}: ConfidenceRingProps) {
  const level = getConfidenceLevel(score);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - score);

  const strokeColors = {
    high:   "#22C55E",
    medium: "#F59E0B",
    low:    "#EF4444",
  };

  return (
    <div className={cn("relative inline-flex items-center justify-center", className)}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#E2E8F0"
          strokeWidth={strokeWidth}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={strokeColors[level]}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 1, ease: [0.4, 0, 0.2, 1], delay: 0.3 }}
        />
      </svg>
      <span
        className={cn(
          "absolute text-xs font-bold font-mono tabular-nums",
          textColors[level]
        )}
      >
        {formatConfidence(score)}
      </span>
    </div>
  );
}
