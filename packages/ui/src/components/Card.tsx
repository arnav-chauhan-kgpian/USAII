"use client";
import * as React from "react";
import { motion } from "framer-motion";
import { cn } from "../lib/utils";
import { cardHover } from "../../src/lib/animations";

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  hover?: boolean;
  glass?: boolean;
  padding?: "none" | "sm" | "md" | "lg" | "xl";
  children: React.ReactNode;
}

const paddingStyles = {
  none: "",
  sm: "p-4",
  md: "p-5",
  lg: "p-6",
  xl: "p-8",
};

export function Card({
  hover = false,
  glass = false,
  padding = "md",
  children,
  className,
  ...props
}: CardProps) {
  const base = cn(
    "rounded-2xl border border-border/60",
    glass ? "glass" : "bg-surface shadow-card",
    paddingStyles[padding],
    className
  );

  if (hover) {
    return (
      <motion.div
        className={cn(base, "cursor-default")}
        variants={cardHover}
        initial="rest"
        whileHover="hover"
        {...(props as React.HTMLAttributes<HTMLDivElement> & object)}
      >
        {children}
      </motion.div>
    );
  }

  return (
    <div className={base} {...props}>
      {children}
    </div>
  );
}

export function CardHeader({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("flex items-start justify-between gap-3 mb-4", className)}>
      {children}
    </div>
  );
}

export function CardTitle({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <h3 className={cn("text-base font-semibold text-content-primary", className)}>
      {children}
    </h3>
  );
}

export function CardDescription({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <p className={cn("text-sm text-content-tertiary mt-0.5", className)}>{children}</p>
  );
}

export function CardContent({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={cn("", className)}>{children}</div>;
}

export function CardFooter({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("mt-4 pt-4 border-t border-border/60 flex items-center gap-3", className)}>
      {children}
    </div>
  );
}
