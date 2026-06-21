"use client";
import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";

interface TypewriterTextProps {
  text: string;
  charsPerStep?: number;
  stepMs?: number;
  onComplete?: () => void;
  showCursor?: boolean;
  className?: string;
}

export function TypewriterText({
  text,
  charsPerStep = 3,
  stepMs = 18,
  onComplete,
  showCursor = true,
  className,
}: TypewriterTextProps) {
  const [displayed, setDisplayed] = useState("");
  const [done, setDone] = useState(false);
  const callbackRef = useRef(onComplete);
  callbackRef.current = onComplete;

  useEffect(() => {
    let i = 0;
    setDisplayed("");
    setDone(false);
    const interval = setInterval(() => {
      i += charsPerStep;
      if (i >= text.length) {
        setDisplayed(text);
        setDone(true);
        clearInterval(interval);
        callbackRef.current?.();
      } else {
        setDisplayed(text.slice(0, i));
      }
    }, stepMs);
    return () => clearInterval(interval);
  }, [text, charsPerStep, stepMs]);

  return (
    <span className={className}>
      {displayed}
      {showCursor && !done && (
        <motion.span
          animate={{ opacity: [1, 0, 1] }}
          transition={{ repeat: Infinity, duration: 0.7 }}
          className="inline-block w-0.5 h-4 bg-current ml-0.5 align-middle"
        />
      )}
    </span>
  );
}
