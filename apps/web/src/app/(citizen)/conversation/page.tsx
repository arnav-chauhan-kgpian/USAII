"use client";
import React from "react";
import { motion } from "framer-motion";
import { LiveCaseWorker } from "@/components/chat/LiveCaseWorker";
import { staggerContainer, staggerItem } from "@/lib/animations";

export default function ConversationPage() {
  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col">
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="h-full flex flex-col gap-5"
      >
        <motion.div variants={staggerItem}>
          <h1 className="text-2xl font-extrabold text-content-primary">AI Case Worker</h1>
          <p className="text-sm text-content-secondary mt-0.5">
            A live LLM (Groq) gathers your situation in plain conversation, then hands a structured
            profile to the deterministic engine. The AI never decides eligibility — it only listens
            and explains.
          </p>
        </motion.div>

        <motion.div variants={staggerItem} className="flex-1 min-h-0">
          <LiveCaseWorker />
        </motion.div>
      </motion.div>
    </div>
  );
}
