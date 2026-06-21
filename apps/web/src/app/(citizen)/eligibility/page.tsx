"use client";
import React from "react";
import { motion } from "framer-motion";
import { BenefitsGrid } from "@/components/eligibility/BenefitsGrid";
import { staggerContainer, staggerItem } from "@/lib/animations";

export default function EligibilityPage() {
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      <motion.div variants={staggerItem}>
        <h1 className="text-3xl font-extrabold text-content-primary">My Benefits</h1>
        <p className="text-content-secondary mt-1">
          Programs you may qualify for, ranked by confidence. Updated as you share more information.
        </p>
      </motion.div>

      <motion.div variants={staggerItem}>
        <BenefitsGrid />
      </motion.div>
    </motion.div>
  );
}
