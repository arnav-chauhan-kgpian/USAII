"use client";
import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload,
  File,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Loader2,
  Eye,
  Trash2,
  FileText,
  Image,
  CloudUpload,
} from "lucide-react";
import { cn } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";

type DocStatus = "idle" | "uploading" | "processing" | "verified" | "rejected" | "needs_review";

interface DocumentItem {
  id: string;
  file: File;
  type: string;
  status: DocStatus;
  progress: number;
  extractedFields?: Record<string, string>;
  confidence?: number;
  flags?: string[];
}

const REQUIRED_DOCS = [
  { type: "proof_of_income", label: "Proof of Income", examples: "Pay stub, W-2, bank statement" },
  { type: "government_id", label: "Government ID", examples: "Driver's license, passport, state ID" },
  { type: "utility_bill", label: "Utility Bill / Proof of Address", examples: "Electric, gas, or water bill (last 60 days)" },
  { type: "birth_certificate", label: "Birth Certificate (children)", examples: "For each child in household" },
];

const statusConfig: Record<DocStatus, { label: string; color: string; icon: React.ReactNode }> = {
  idle:       { label: "Ready",       color: "neutral",  icon: <File size={14} /> },
  uploading:  { label: "Uploading…",  color: "primary",  icon: <Loader2 size={14} className="animate-spin" /> },
  processing: { label: "Analyzing…",  color: "primary",  icon: <Loader2 size={14} className="animate-spin" /> },
  verified:   { label: "Verified",    color: "success",  icon: <CheckCircle2 size={14} /> },
  rejected:   { label: "Rejected",    color: "error",    icon: <XCircle size={14} /> },
  needs_review:{ label: "Needs Review", color: "warning", icon: <AlertCircle size={14} /> },
};

export function DocumentUploadWidget() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [activeType, setActiveType] = useState(REQUIRED_DOCS[0].type);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const newDocs = acceptedFiles.map((file) => ({
      id: Math.random().toString(36).slice(2),
      file,
      type: activeType,
      status: "uploading" as DocStatus,
      progress: 0,
    }));

    setDocuments((prev) => [...prev, ...newDocs]);

    // Simulate upload + OCR processing
    newDocs.forEach((doc) => {
      let progress = 0;
      const uploadInterval = setInterval(() => {
        progress += Math.random() * 25;
        if (progress >= 100) {
          progress = 100;
          clearInterval(uploadInterval);
          setDocuments((prev) =>
            prev.map((d) =>
              d.id === doc.id ? { ...d, progress: 100, status: "processing" } : d
            )
          );

          // Simulate OCR
          setTimeout(() => {
            setDocuments((prev) =>
              prev.map((d) =>
                d.id === doc.id
                  ? {
                      ...d,
                      status: "verified",
                      confidence: 0.91 + Math.random() * 0.08,
                      extractedFields: {
                        "Employer": "Acme Corporation",
                        "Pay Period": "Jan 1–15, 2026",
                        "Gross Income": "$1,166.67",
                        "Net Income": "$892.34",
                      },
                    }
                  : d
              )
            );
          }, 2000);
        } else {
          setDocuments((prev) =>
            prev.map((d) => (d.id === doc.id ? { ...d, progress } : d))
          );
        }
      }, 100);
    });
  }, [activeType]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/jpeg": [".jpg", ".jpeg"],
      "image/png": [".png"],
      "image/webp": [".webp"],
    },
    maxSize: 10 * 1024 * 1024,
  });

  const completedCount = REQUIRED_DOCS.filter((req) =>
    documents.some((d) => d.type === req.type && d.status === "verified")
  ).length;

  return (
    <div className="space-y-5">
      {/* Progress header */}
      <div className="bg-surface rounded-2xl border border-border p-5 shadow-card">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-content-primary">Document Checklist</h3>
          <Badge variant={completedCount === REQUIRED_DOCS.length ? "success" : "primary"}>
            {completedCount}/{REQUIRED_DOCS.length} complete
          </Badge>
        </div>
        <div className="w-full bg-background-secondary rounded-full h-2 overflow-hidden">
          <motion.div
            className="h-full bg-gradient-blue-teal rounded-full"
            initial={{ width: 0 }}
            animate={{ width: `${(completedCount / REQUIRED_DOCS.length) * 100}%` }}
            transition={{ duration: 0.5, ease: [0.4, 0, 0.2, 1] }}
          />
        </div>

        {/* Doc type selector */}
        <div className="mt-4 space-y-2">
          {REQUIRED_DOCS.map((req) => {
            const uploaded = documents.find((d) => d.type === req.type);
            const isVerified = uploaded?.status === "verified";
            return (
              <button
                key={req.type}
                onClick={() => setActiveType(req.type)}
                className={cn(
                  "w-full flex items-center justify-between px-4 py-3 rounded-xl border text-sm transition-all duration-150 text-left",
                  activeType === req.type
                    ? "border-primary-300 bg-primary-50"
                    : isVerified
                    ? "border-success/30 bg-success-light/40"
                    : "border-border bg-background hover:border-primary-200"
                )}
              >
                <div className="flex items-center gap-3">
                  {isVerified ? (
                    <CheckCircle2 size={16} className="text-success flex-shrink-0" />
                  ) : (
                    <div className={cn(
                      "w-4 h-4 rounded-full border-2 flex-shrink-0",
                      activeType === req.type ? "border-primary" : "border-border"
                    )} />
                  )}
                  <div>
                    <p className={cn("font-medium text-sm", isVerified ? "text-success-dark" : "text-content-primary")}>
                      {req.label}
                    </p>
                    <p className="text-2xs text-content-tertiary mt-0.5">{req.examples}</p>
                  </div>
                </div>
                {uploaded && !isVerified && (
                  <Badge variant={statusConfig[uploaded.status].color as any} className="flex-shrink-0">
                    {statusConfig[uploaded.status].label}
                  </Badge>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={cn(
          "relative border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-200",
          isDragActive
            ? "border-primary bg-primary-50 scale-[1.01]"
            : "border-border hover:border-primary-300 hover:bg-primary-50/30 bg-surface"
        )}
      >
        <input {...getInputProps()} />
        <motion.div
          animate={isDragActive ? { scale: 1.1 } : { scale: 1 }}
          transition={{ type: "spring", stiffness: 400, damping: 25 }}
          className="space-y-3"
        >
          <div className={cn(
            "w-14 h-14 rounded-2xl flex items-center justify-center mx-auto transition-colors",
            isDragActive ? "bg-primary text-white" : "bg-background-secondary text-content-tertiary"
          )}>
            <CloudUpload size={24} />
          </div>
          <div>
            <p className={cn("text-sm font-semibold", isDragActive ? "text-primary" : "text-content-primary")}>
              {isDragActive ? "Drop to upload" : "Drag & drop your document here"}
            </p>
            <p className="text-xs text-content-tertiary mt-1">
              or <span className="text-primary font-medium">browse files</span>
            </p>
            <p className="text-2xs text-content-disabled mt-2">PDF, JPG, PNG up to 10MB</p>
          </div>
        </motion.div>

        {isDragActive && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="absolute inset-0 rounded-2xl border-2 border-primary bg-primary-50/80 flex items-center justify-center"
          >
            <p className="text-primary font-semibold text-lg">Release to upload</p>
          </motion.div>
        )}
      </div>

      {/* Uploaded files */}
      <AnimatePresence>
        {documents.length > 0 && (
          <div className="space-y-3">
            <h4 className="text-sm font-semibold text-content-secondary">Uploaded files</h4>
            {documents.map((doc) => (
              <DocumentRow
                key={doc.id}
                doc={doc}
                onRemove={() => setDocuments((prev) => prev.filter((d) => d.id !== doc.id))}
              />
            ))}
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}

function DocumentRow({
  doc,
  onRemove,
}: {
  doc: DocumentItem;
  onRemove: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const config = statusConfig[doc.status];
  const isImage = doc.file.type.startsWith("image/");

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="bg-surface rounded-xl border border-border shadow-card overflow-hidden"
    >
      <div className="flex items-center gap-3 px-4 py-3">
        {/* File icon */}
        <div className={cn(
          "w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0",
          doc.status === "verified" ? "bg-success-light" : "bg-background-secondary"
        )}>
          {isImage ? (
            <Image size={16} className={doc.status === "verified" ? "text-success-dark" : "text-content-tertiary"} />
          ) : (
            <FileText size={16} className={doc.status === "verified" ? "text-success-dark" : "text-content-tertiary"} />
          )}
        </div>

        {/* File info */}
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-content-primary truncate">{doc.file.name}</p>
          <p className="text-2xs text-content-tertiary">
            {(doc.file.size / 1024).toFixed(0)} KB
          </p>
          {(doc.status === "uploading" || doc.status === "processing") && (
            <div className="mt-1.5 w-full bg-background-secondary rounded-full h-1 overflow-hidden">
              <motion.div
                className={cn(
                  "h-full rounded-full",
                  doc.status === "uploading" ? "bg-primary" : "bg-secondary"
                )}
                initial={{ width: 0 }}
                animate={{ width: `${doc.progress}%` }}
                transition={{ duration: 0.2 }}
              />
            </div>
          )}
        </div>

        {/* Status badge */}
        <Badge variant={config.color as any} className="flex-shrink-0 flex items-center gap-1">
          {config.icon}
          {config.label}
        </Badge>

        {/* Actions */}
        <div className="flex items-center gap-1">
          {doc.status === "verified" && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="p-1.5 rounded-lg hover:bg-background transition-colors text-content-tertiary hover:text-primary"
            >
              <Eye size={14} />
            </button>
          )}
          <button
            onClick={onRemove}
            className="p-1.5 rounded-lg hover:bg-error-light transition-colors text-content-tertiary hover:text-error"
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>

      {/* Extracted fields */}
      <AnimatePresence>
        {expanded && doc.extractedFields && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden border-t border-border/60"
          >
            <div className="px-4 py-3 bg-background">
              <p className="text-2xs font-bold text-success-dark uppercase tracking-wide mb-2 flex items-center gap-1.5">
                <CheckCircle2 size={11} />
                AI-extracted fields
              </p>
              {doc.confidence !== undefined && (
                <div className="mb-3">
                  <ConfidenceMeter score={doc.confidence} size="sm" showLabel={false} />
                  <p className="text-2xs text-content-tertiary mt-0.5">Extraction confidence</p>
                </div>
              )}
              <div className="grid grid-cols-2 gap-2">
                {Object.entries(doc.extractedFields).map(([key, value]) => (
                  <div key={key} className="bg-surface rounded-lg px-3 py-2 border border-border/60">
                    <p className="text-2xs text-content-tertiary font-medium">{key}</p>
                    <p className="text-sm font-semibold text-content-primary mt-0.5 font-mono">{value}</p>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
