"use client";
import { motion } from "framer-motion";
import { Check } from "lucide-react";
import { cn } from "../lib/utils";

export type StepStatus = "completed" | "active" | "pending";

export interface Step {
  id: string;
  label: string;
  description?: string;
  status: StepStatus;
  icon?: React.ReactNode;
}

interface ProgressStepsProps {
  steps: Step[];
  orientation?: "horizontal" | "vertical";
  className?: string;
}

export function ProgressSteps({
  steps,
  orientation = "vertical",
  className,
}: ProgressStepsProps) {
  if (orientation === "horizontal") {
    return (
      <div className={cn("flex items-center", className)}>
        {steps.map((step, index) => (
          <div key={step.id} className="flex items-center">
            <HorizontalStepItem step={step} index={index} />
            {index < steps.length - 1 && (
              <div className="flex-1 mx-2">
                <motion.div
                  className="h-0.5 bg-border rounded-full overflow-hidden"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: index * 0.1 }}
                >
                  <motion.div
                    className={cn(
                      "h-full rounded-full",
                      step.status === "completed" ? "bg-primary" : "bg-border"
                    )}
                    initial={{ width: 0 }}
                    animate={{ width: step.status === "completed" ? "100%" : "0%" }}
                    transition={{ duration: 0.5, delay: 0.3 + index * 0.1 }}
                  />
                </motion.div>
              </div>
            )}
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className={cn("space-y-0", className)}>
      {steps.map((step, index) => (
        <VerticalStepItem
          key={step.id}
          step={step}
          index={index}
          isLast={index === steps.length - 1}
        />
      ))}
    </div>
  );
}

function HorizontalStepItem({ step, index }: { step: Step; index: number }) {
  return (
    <motion.div
      className="flex flex-col items-center gap-2"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08 }}
    >
      <StepCircle step={step} />
      <span
        className={cn(
          "text-xs font-medium text-center max-w-[80px] leading-tight",
          step.status === "active" ? "text-primary-700" :
          step.status === "completed" ? "text-content-secondary" :
          "text-content-disabled"
        )}
      >
        {step.label}
      </span>
    </motion.div>
  );
}

function VerticalStepItem({
  step,
  index,
  isLast,
}: {
  step: Step;
  index: number;
  isLast: boolean;
}) {
  return (
    <motion.div
      className="flex gap-4"
      initial={{ opacity: 0, x: -16 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.1, type: "spring", stiffness: 300, damping: 24 }}
    >
      {/* Left: circle + connector */}
      <div className="flex flex-col items-center">
        <StepCircle step={step} />
        {!isLast && (
          <div className="w-0.5 flex-1 my-2 rounded-full overflow-hidden bg-border min-h-[24px]">
            <motion.div
              className={cn(
                "w-full rounded-full",
                step.status === "completed" ? "bg-primary" : "bg-border"
              )}
              initial={{ height: 0 }}
              animate={{ height: step.status === "completed" ? "100%" : "0%" }}
              transition={{ duration: 0.5, delay: 0.4 + index * 0.1 }}
            />
          </div>
        )}
      </div>

      {/* Right: content */}
      <div className={cn("pb-6 pt-0.5", isLast && "pb-0")}>
        <p
          className={cn(
            "text-sm font-semibold leading-tight",
            step.status === "active" ? "text-content-primary" :
            step.status === "completed" ? "text-content-secondary" :
            "text-content-disabled"
          )}
        >
          {step.label}
        </p>
        {step.description && (
          <p className="text-xs text-content-tertiary mt-0.5 leading-relaxed">
            {step.description}
          </p>
        )}
      </div>
    </motion.div>
  );
}

function StepCircle({ step }: { step: Step }) {
  return (
    <motion.div
      className={cn(
        "w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 border-2 transition-colors",
        step.status === "completed"
          ? "bg-primary border-primary"
          : step.status === "active"
          ? "bg-white border-primary shadow-primary"
          : "bg-white border-border"
      )}
      animate={step.status === "active" ? { scale: [1, 1.05, 1] } : {}}
      transition={{ repeat: Infinity, duration: 2, ease: "easeInOut" }}
    >
      {step.status === "completed" ? (
        <Check size={14} className="text-white stroke-[3]" />
      ) : step.icon ? (
        <span className={cn(
          "text-sm",
          step.status === "active" ? "text-primary" : "text-content-disabled"
        )}>
          {step.icon}
        </span>
      ) : (
        <span
          className={cn(
            "text-xs font-bold",
            step.status === "active" ? "text-primary" : "text-content-disabled"
          )}
        />
      )}
    </motion.div>
  );
}
