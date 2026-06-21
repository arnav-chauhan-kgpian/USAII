"use client";
import React, { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  CreditCard, FileText, Wallet, CheckCircle2, AlertTriangle, ArrowRight,
  Sparkles, Zap, Upload,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { DEMO_DOCUMENTS, MISSING_DOCUMENTS, DemoDocument } from "../seed/documents";
import { useDemoStore } from "../story/useDemoStore";
import { OCRScanner } from "../animations/OCRScanner";
import { scaledDelay } from "../mock_api/mock_client";
import { staggerContainer, fadeInUp, popIn } from "../animations/variants";

const ICON_MAP: Record<string, React.FC<{ size?: number; className?: string }>> = {
  CreditCard, FileText, Wallet, Zap,
};

type DocState = "queued" | "scanning" | "extracted" | "verified";

export function DocumentsScene() {
  const { nextStep, setDocumentsProcessed, setDocumentsVerified } = useDemoStore();
  const [docStates, setDocStates] = useState<DocState[]>(
    DEMO_DOCUMENTS.map(() => "queued"),
  );
  const [revealedFields, setRevealedFields] = useState<number[]>(DEMO_DOCUMENTS.map(() => 0));
  const [activeDocIndex, setActiveDocIndex] = useState<number | null>(null);

  // Sequence: scan doc 0 → extract → verify → next doc
  useEffect(() => {
    let cancelled = false;

    const processDocument = async (docIdx: number) => {
      if (cancelled) return;
      const doc = DEMO_DOCUMENTS[docIdx];
      setActiveDocIndex(docIdx);
      setDocStates((prev) => {
        const next = [...prev]; next[docIdx] = "scanning"; return next;
      });

      // Wait for scan animation
      await new Promise((r) => setTimeout(r, scaledDelay(900)));
      if (cancelled) return;

      setDocStates((prev) => {
        const next = [...prev]; next[docIdx] = "extracted"; return next;
      });

      // Reveal fields one at a time
      for (let f = 1; f <= doc.extractedFields.length; f++) {
        await new Promise((r) => setTimeout(r, scaledDelay(220)));
        if (cancelled) return;
        setRevealedFields((prev) => {
          const next = [...prev]; next[docIdx] = f; return next;
        });
      }

      await new Promise((r) => setTimeout(r, scaledDelay(600)));
      if (cancelled) return;

      setDocStates((prev) => {
        const next = [...prev]; next[docIdx] = "verified"; return next;
      });
      setDocumentsVerified(docIdx + 1);

      await new Promise((r) => setTimeout(r, scaledDelay(500)));
      setDocumentsProcessed(docIdx + 1);
    };

    (async () => {
      await new Promise((r) => setTimeout(r, scaledDelay(300)));
      for (let i = 0; i < DEMO_DOCUMENTS.length; i++) {
        if (cancelled) break;
        await processDocument(i);
      }
      setActiveDocIndex(null);
    })();

    return () => { cancelled = true; };
  }, []);

  const allDone = docStates.every((s) => s === "verified");

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6"
      >
        <h2 className="text-3xl font-extrabold text-content-primary">Document Intelligence</h2>
        <p className="text-content-secondary mt-1">
          Sarah uploads 3 documents — the AI reads, extracts, and verifies each one with confidence scoring.
        </p>
      </motion.div>

      <div className="grid lg:grid-cols-3 gap-5">
        {DEMO_DOCUMENTS.map((doc, i) => (
          <DocumentCard
            key={doc.documentType}
            doc={doc}
            state={docStates[i]}
            revealedFields={revealedFields[i]}
            isActive={activeDocIndex === i}
          />
        ))}
      </div>

      {/* Missing doc prompt */}
      {allDone && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="mt-6"
        >
          <div className="bg-warning-light/50 border border-warning/30 rounded-2xl p-5 flex items-start gap-4">
            <div className="w-11 h-11 rounded-2xl bg-warning-light flex items-center justify-center flex-shrink-0">
              <AlertTriangle size={18} className="text-warning-dark" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-semibold text-warning-dark">
                Still need: {MISSING_DOCUMENTS[0].label}
              </p>
              <p className="text-xs text-warning-dark/80 mt-1">
                {MISSING_DOCUMENTS[0].examples}. Required for{" "}
                {MISSING_DOCUMENTS[0].requiredFor.join(" & ")}. Takes about {MISSING_DOCUMENTS[0].estimatedMinutes} minutes.
              </p>
            </div>
            <button
              onClick={nextStep}
              className="flex items-center gap-1.5 bg-warning text-white text-xs font-semibold px-3 py-2 rounded-xl hover:bg-warning-dark transition-colors flex-shrink-0"
            >
              <Upload size={12} />
              Upload
            </button>
          </div>
        </motion.div>
      )}

      {/* Summary banner */}
      <AnimatePresence>
        {allDone && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.5 }}
            className="mt-6 grid grid-cols-3 gap-4"
          >
            {[
              { label: "Identity Verified", value: "Driver's License", color: "success" },
              { label: "Income Verified", value: "$28,000 / yr", color: "success" },
              { label: "Residence Verified", value: "Austin, TX", color: "success" },
            ].map((item, i) => (
              <motion.div
                key={item.label}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.6 + i * 0.1 }}
                className="bg-success-light/40 border border-success/30 rounded-2xl p-4 flex items-center gap-3"
              >
                <CheckCircle2 size={20} className="text-success-dark flex-shrink-0" />
                <div>
                  <p className="text-2xs text-success-dark/70 font-medium uppercase tracking-wider">{item.label}</p>
                  <p className="text-sm font-bold text-success-dark">{item.value}</p>
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {allDone && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.9 }}
          className="mt-6 flex justify-center"
        >
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={nextStep}
            className="inline-flex items-center gap-2 bg-primary text-white font-semibold px-7 py-3 rounded-2xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all"
          >
            See human review in action
            <ArrowRight size={16} />
          </motion.button>
        </motion.div>
      )}
    </div>
  );
}

// ─── Document card ───────────────────────────────────────────────────────────

function DocumentCard({
  doc, state, revealedFields, isActive,
}: {
  doc: DemoDocument;
  state: DocState;
  revealedFields: number;
  isActive: boolean;
}) {
  const Icon = ICON_MAP[doc.iconName] ?? FileText;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ type: "spring", stiffness: 240, damping: 22 }}
      className={cn(
        "bg-surface rounded-2xl border shadow-card overflow-hidden transition-all",
        isActive && "border-primary-300 shadow-primary",
        state === "verified" && "border-success/30",
      )}
    >
      {/* Header with thumbnail */}
      <div className="p-5 flex flex-col items-center gap-3 border-b border-border/60 bg-background/40">
        <OCRScanner
          running={state === "scanning"}
          thumbnailGradient={doc.thumbnailColor}
          iconNode={<Icon size={28} className="text-white" />}
        />
        <div className="text-center">
          <p className="text-sm font-semibold text-content-primary">{doc.label}</p>
          <p className="text-2xs text-content-tertiary mt-0.5">
            {doc.filename} · {doc.fileSizeKb} KB
          </p>
        </div>
        <StatusPill state={state} />
      </div>

      {/* Extracted fields */}
      <div className="p-4 space-y-2 min-h-[280px]">
        <p className="text-2xs font-bold text-content-tertiary uppercase tracking-wider mb-2 flex items-center gap-1.5">
          <Sparkles size={9} />
          AI-Extracted Fields
        </p>
        {doc.extractedFields.slice(0, revealedFields).map((field, i) => (
          <motion.div
            key={field.label}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ type: "spring", stiffness: 380, damping: 24 }}
            className="flex items-start justify-between gap-3 p-2.5 rounded-lg bg-background border border-border/60"
          >
            <div className="min-w-0 flex-1">
              <p className="text-2xs text-content-tertiary font-medium">{field.label}</p>
              <p className="text-xs font-semibold text-content-primary truncate font-mono">{field.value}</p>
            </div>
            <span className={cn(
              "text-2xs font-bold font-mono px-1.5 py-0.5 rounded",
              field.confidence >= 0.95 ? "text-success-dark bg-success-light"
                : field.confidence >= 0.85 ? "text-primary bg-primary-50"
                : "text-warning-dark bg-warning-light",
            )}>
              {Math.round(field.confidence * 100)}%
            </span>
          </motion.div>
        ))}
        {state === "scanning" && (
          <div className="space-y-2 mt-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-9 rounded-lg shimmer" />
            ))}
          </div>
        )}
      </div>

      {/* Verification findings */}
      {state === "verified" && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="px-4 pb-4"
        >
          <div className="pt-3 border-t border-border/60">
            <p className="text-2xs font-bold text-success-dark uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <CheckCircle2 size={9} />
              Verification
            </p>
            <div className="space-y-1">
              {doc.verificationFindings.map((finding, i) => (
                <div key={i} className="flex items-center gap-1.5 text-2xs text-success-dark">
                  <CheckCircle2 size={10} />
                  {finding}
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      )}
    </motion.div>
  );
}

function StatusPill({ state }: { state: DocState }) {
  if (state === "queued") return <Badge variant="neutral" dot>Queued</Badge>;
  if (state === "scanning") return <Badge variant="primary" dot>Scanning</Badge>;
  if (state === "extracted") return <Badge variant="primary" dot>Extracting</Badge>;
  return <Badge variant="success" dot>Verified</Badge>;
}
