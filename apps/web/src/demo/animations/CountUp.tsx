"use client";
import React, { useEffect, useRef, useState } from "react";
import { useInView } from "framer-motion";

interface CountUpProps {
  to: number;
  duration?: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  className?: string;
}

export function CountUp({
  to, duration = 1.4, prefix = "", suffix = "", decimals = 0, className,
}: CountUpProps) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true, margin: "-20% 0px" });
  const [value, setValue] = useState(0);

  useEffect(() => {
    if (!inView) return;
    const startTime = performance.now();
    let raf = 0;

    const tick = (now: number) => {
      const elapsed = (now - startTime) / 1000;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(eased * to);
      if (progress < 1) raf = requestAnimationFrame(tick);
      else setValue(to);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [inView, to, duration]);

  const formatted = decimals > 0
    ? value.toFixed(decimals)
    : Math.round(value).toLocaleString();

  return (
    <span ref={ref} className={className}>
      {prefix}{formatted}{suffix}
    </span>
  );
}

interface ConfidenceCounterProps {
  value: number;            // 0–1
  size?: "sm" | "md" | "lg";
  color?: "success" | "warning" | "error" | "primary";
  duration?: number;
}

export function ConfidenceCounter({
  value, size = "md", color = "primary", duration = 1.2,
}: ConfidenceCounterProps) {
  const fontSize = size === "lg" ? "text-3xl" : size === "md" ? "text-xl" : "text-base";
  const colorClass = {
    success: "text-success-dark",
    warning: "text-warning-dark",
    error:   "text-error-dark",
    primary: "text-primary",
  }[color];
  return (
    <CountUp
      to={value * 100}
      duration={duration}
      suffix="%"
      className={`${fontSize} ${colorClass} font-extrabold font-mono tabular-nums`}
    />
  );
}
