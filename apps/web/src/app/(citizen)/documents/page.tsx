"use client";
import React from "react";
import { motion } from "framer-motion";
import { DocumentUploadWidget } from "@/components/documents/DocumentUploadWidget";
import { staggerContainer, staggerItem } from "@/lib/animations";
import { Shield, Info } from "lucide-react";

export default function DocumentsPage() {
  return (
    <motion.div
      variants={staggerContainer}
      initial="hidden"
      animate="visible"
      className="space-y-6 max-w-2xl"
    >
      <motion.div variants={staggerItem}>
        <h1 className="text-3xl font-extrabold text-content-primary">Documents</h1>
        <p className="text-content-secondary mt-1">
          Upload required documents. Our AI extracts and verifies information automatically.
        </p>
      </motion.div>

      {/* Security notice */}
      <motion.div
        variants={staggerItem}
        className="flex items-start gap-3 bg-primary-50 border border-primary-100 rounded-xl px-4 py-3"
      >
        <Shield size={16} className="text-primary mt-0.5 flex-shrink-0" />
        <div>
          <p className="text-sm font-medium text-primary-800">Your documents are encrypted</p>
          <p className="text-xs text-primary-600 mt-0.5">
            Files are encrypted at rest and in transit. Only you and your assigned case worker can access them.
          </p>
        </div>
      </motion.div>

      <motion.div variants={staggerItem}>
        <DocumentUploadWidget />
      </motion.div>
    </motion.div>
  );
}
