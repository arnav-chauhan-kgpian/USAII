"use client";
import React from "react";
import { motion } from "framer-motion";
import { cn } from "@sentinel/ui/lib/utils";

interface OCRScannerProps {
  running: boolean;
  thumbnailGradient: string;
  iconNode?: React.ReactNode;
  size?: "sm" | "md" | "lg";
  className?: string;
}

/**
 * Visualizes a scanning beam sweeping across a document.
 * The beam fades in, sweeps top-to-bottom, fades out, then loops.
 */
export function OCRScanner({
  running,
  thumbnailGradient,
  iconNode,
  size = "md",
  className,
}: OCRScannerProps) {
  const dimensions = {
    sm: { w: 96,  h: 132 },
    md: { w: 132, h: 180 },
    lg: { w: 180, h: 240 },
  }[size];

  return (
    <div
      className={cn("relative rounded-2xl overflow-hidden shadow-card", className)}
      style={{
        width: dimensions.w,
        height: dimensions.h,
        background: thumbnailGradient,
      }}
    >
      {/* Document content placeholder lines */}
      <div className="absolute inset-0 p-3 flex flex-col gap-1.5">
        {[40, 80, 65, 90, 70, 50, 85, 45, 75].map((width, i) => (
          <div
            key={i}
            className="h-1.5 rounded-full bg-white/30"
            style={{ width: `${width}%` }}
          />
        ))}
      </div>

      {/* Center icon */}
      {iconNode && (
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="bg-white/20 backdrop-blur-sm rounded-2xl p-3">{iconNode}</div>
        </div>
      )}

      {/* Scan beam */}
      {running && (
        <>
          {/* Soft glow */}
          <motion.div
            className="absolute left-0 right-0 h-24 pointer-events-none"
            style={{
              background:
                "linear-gradient(180deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.7) 50%, rgba(255,255,255,0) 100%)",
              filter: "blur(8px)",
            }}
            initial={{ y: -100 }}
            animate={{ y: dimensions.h + 30 }}
            transition={{
              duration: 1.6,
              repeat: Infinity,
              ease: "linear",
            }}
          />
          {/* Sharp center line */}
          <motion.div
            className="absolute left-0 right-0 h-0.5 bg-white shadow-[0_0_8px_rgba(255,255,255,0.95)]"
            initial={{ y: -2 }}
            animate={{ y: dimensions.h + 2 }}
            transition={{
              duration: 1.6,
              repeat: Infinity,
              ease: "linear",
            }}
          />
          {/* Corner brackets */}
          {[
            { top: 0, left: 0, rotate: 0 },
            { top: 0, right: 0, rotate: 90 },
            { bottom: 0, right: 0, rotate: 180 },
            { bottom: 0, left: 0, rotate: 270 },
          ].map((pos, i) => (
            <motion.div
              key={i}
              className="absolute w-6 h-6 pointer-events-none"
              style={{ ...pos, transform: `rotate(${pos.rotate}deg)` }}
              initial={{ opacity: 0 }}
              animate={{ opacity: [0, 1, 1, 0] }}
              transition={{ duration: 1.6, repeat: Infinity }}
            >
              <div className="absolute top-1 left-1 w-4 h-0.5 bg-white" />
              <div className="absolute top-1 left-1 w-0.5 h-4 bg-white" />
            </motion.div>
          ))}
        </>
      )}
    </div>
  );
}
