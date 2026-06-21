import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

export function formatConfidence(score: number): string {
  return `${Math.round(score * 100)}%`;
}

export function getConfidenceLevel(score: number): "high" | "medium" | "low" {
  if (score >= 0.85) return "high";
  if (score >= 0.60) return "medium";
  return "low";
}

export function getConfidenceColor(score: number): string {
  const level = getConfidenceLevel(score);
  return {
    high:   "text-success-dark",
    medium: "text-warning-dark",
    low:    "text-error-dark",
  }[level];
}

export function getConfidenceBg(score: number): string {
  const level = getConfidenceLevel(score);
  return {
    high:   "bg-success-light text-success-dark",
    medium: "bg-warning-light text-warning-dark",
    low:    "bg-error-light text-error-dark",
  }[level];
}

export function getConfidenceBarColor(score: number): string {
  const level = getConfidenceLevel(score);
  return {
    high:   "bg-success",
    medium: "bg-warning",
    low:    "bg-error",
  }[level];
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function truncate(str: string, maxLength: number): string {
  if (str.length <= maxLength) return str;
  return str.slice(0, maxLength) + "…";
}

export function getInitials(name: string): string {
  return name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
}
