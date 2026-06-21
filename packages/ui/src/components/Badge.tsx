import * as React from "react";
import { cn } from "../lib/utils";

type BadgeVariant = "success" | "warning" | "error" | "primary" | "secondary" | "neutral" | "outline";

interface BadgeProps {
  variant?: BadgeVariant;
  dot?: boolean;
  children: React.ReactNode;
  className?: string;
}

const variantStyles: Record<BadgeVariant, string> = {
  success:   "bg-success-light text-success-dark",
  warning:   "bg-warning-light text-warning-dark",
  error:     "bg-error-light text-error-dark",
  primary:   "bg-primary-50 text-primary-700",
  secondary: "bg-secondary-50 text-secondary-700",
  neutral:   "bg-background-secondary text-content-secondary",
  outline:   "bg-transparent border border-border text-content-secondary",
};

const dotColors: Record<BadgeVariant, string> = {
  success:   "bg-success",
  warning:   "bg-warning",
  error:     "bg-error",
  primary:   "bg-primary",
  secondary: "bg-secondary",
  neutral:   "bg-content-tertiary",
  outline:   "bg-content-tertiary",
};

export function Badge({ variant = "neutral", dot = false, children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold",
        variantStyles[variant],
        className
      )}
    >
      {dot && (
        <span className={cn("w-1.5 h-1.5 rounded-full flex-shrink-0", dotColors[variant])} />
      )}
      {children}
    </span>
  );
}
