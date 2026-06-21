"use client";
import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowLeft, Shield, Eye, Lock } from "lucide-react";
import { LiveAuditView } from "@/demo/trust/LiveAuditView";

export default function AuditPage() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-sticky glass border-b border-border/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
          <Link
            href="/demo"
            className="flex items-center gap-2 text-sm text-content-secondary hover:text-content-primary transition-colors"
          >
            <ArrowLeft size={14} />
            Back to demo
          </Link>
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-content-primary flex items-center justify-center">
              <Eye size={13} className="text-white" />
            </div>
            <span className="text-sm font-extrabold text-content-primary">Live Audit Experience</span>
          </div>
          <div className="hidden sm:flex items-center gap-1.5 text-2xs text-content-tertiary">
            <Lock size={11} />
            Append-only · SHA-256 protected
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8 max-w-3xl"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-content-primary/5 border border-content-primary/10 mb-4">
            <Shield size={12} className="text-content-primary" />
            <span className="text-2xs font-semibold text-content-primary uppercase tracking-widest">
              Trust Layer · Visualization
            </span>
          </div>
          <h1 className="text-4xl lg:text-5xl font-extrabold text-content-primary leading-tight">
            Every decision is <span className="gradient-text">observable</span>.
          </h1>
          <p className="text-lg text-content-secondary mt-3 leading-relaxed">
            Most AI systems are black boxes. Ours is glass. Below is the real-time audit trail of
            Sarah's eligibility evaluation — every rule, every confidence update, every escalation,
            cryptographically sealed.
          </p>
        </motion.div>

        <LiveAuditView autoplay={true} />

        {/* Below-the-fold context */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="mt-12 grid sm:grid-cols-3 gap-4"
        >
          <ContextCard
            title="Append-only"
            body="Audit records can never be modified or deleted. PostgreSQL CREATE RULE enforces this at the database layer — not policy, code."
          />
          <ContextCard
            title="SHA-256 verified"
            body="Every record is checksummed over its canonical content. If anyone tampers with the JSONB payload, integrity verification fails on read."
          />
          <ContextCard
            title="Replayable"
            body="Audit records preserve full input snapshots — citizen profile, rule versions, engine version. Any decision can be re-run six months later and reproduce."
          />
        </motion.div>
      </main>
    </div>
  );
}

function ContextCard({ title, body }: { title: string; body: string }) {
  return (
    <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
      <p className="text-sm font-bold text-content-primary mb-2">{title}</p>
      <p className="text-xs text-content-secondary leading-relaxed">{body}</p>
    </div>
  );
}
