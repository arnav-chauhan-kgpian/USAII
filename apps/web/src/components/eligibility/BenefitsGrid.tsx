"use client";
import React, { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Sparkles,
  Filter,
  SortAsc,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  DollarSign,
  Clock,
  FileText,
} from "lucide-react";
import { cn, formatCurrency, formatConfidence } from "@sentinel/ui/lib/utils";
import { Badge } from "@sentinel/ui/components/Badge";
import { ConfidenceMeter } from "@sentinel/ui/components/ConfidenceMeter";
import { staggerContainer, staggerItem } from "@/lib/animations";

interface BenefitCard {
  id: string;
  programCode: string;
  programName: string;
  agency: string;
  level: "federal" | "state" | "local";
  eligible: boolean;
  confidence: number;
  estimatedMonthlyBenefit?: number;
  requiredDocuments: string[];
  deadline?: string;
  description: string;
}

const MOCK_BENEFITS: BenefitCard[] = [
  {
    id: "1",
    programCode: "SNAP",
    programName: "SNAP Food Benefits",
    agency: "USDA",
    level: "federal",
    eligible: true,
    confidence: 0.94,
    estimatedMonthlyBenefit: 586,
    requiredDocuments: ["Proof of income", "ID", "Utility bill"],
    description: "Monthly food assistance for groceries at authorized retailers.",
  },
  {
    id: "2",
    programCode: "MEDICAID",
    programName: "Medicaid",
    agency: "CMS / HHS",
    level: "federal",
    eligible: true,
    confidence: 0.89,
    requiredDocuments: ["ID", "Proof of income", "Birth certificate"],
    description: "Free or low-cost comprehensive health coverage.",
  },
  {
    id: "3",
    programCode: "CHIP",
    programName: "Children's Health Insurance",
    agency: "CMS / HHS",
    level: "federal",
    eligible: true,
    confidence: 0.92,
    requiredDocuments: ["Children's birth certificate", "ID", "Proof of income"],
    description: "Low-cost health coverage for children up to age 19.",
  },
  {
    id: "4",
    programCode: "TANF",
    programName: "TANF Cash Assistance",
    agency: "HHS",
    level: "federal",
    eligible: true,
    confidence: 0.76,
    estimatedMonthlyBenefit: 400,
    requiredDocuments: ["ID", "Birth certificates", "Proof of income"],
    deadline: "Rolling enrollment",
    description: "Monthly cash assistance for families with children.",
  },
  {
    id: "5",
    programCode: "LIHEAP",
    programName: "Energy Assistance (LIHEAP)",
    agency: "HHS",
    level: "federal",
    eligible: true,
    confidence: 0.82,
    estimatedMonthlyBenefit: 120,
    requiredDocuments: ["Utility bill", "ID", "Proof of income"],
    deadline: "Dec 31, 2026",
    description: "Help paying heating and cooling energy costs.",
  },
  {
    id: "6",
    programCode: "WIC",
    programName: "WIC Nutrition Program",
    agency: "USDA",
    level: "federal",
    eligible: false,
    confidence: 0.31,
    requiredDocuments: ["ID", "Proof of income", "Medical records"],
    description: "Nutrition support for pregnant women and young children.",
  },
];

type FilterType = "all" | "eligible" | "review";
type SortType = "confidence" | "benefit" | "name";

export function BenefitsGrid() {
  const [filter, setFilter] = useState<FilterType>("all");
  const [sort, setSort] = useState<SortType>("confidence");

  const filtered = MOCK_BENEFITS
    .filter((b) => {
      if (filter === "eligible") return b.eligible;
      if (filter === "review") return !b.eligible || b.confidence < 0.80;
      return true;
    })
    .sort((a, b) => {
      if (sort === "confidence") return b.confidence - a.confidence;
      if (sort === "benefit") return (b.estimatedMonthlyBenefit ?? 0) - (a.estimatedMonthlyBenefit ?? 0);
      return a.programName.localeCompare(b.programName);
    });

  const totalMonthly = MOCK_BENEFITS
    .filter((b) => b.eligible && b.estimatedMonthlyBenefit)
    .reduce((sum, b) => sum + (b.estimatedMonthlyBenefit ?? 0), 0);

  return (
    <div className="space-y-6">
      {/* Summary banner */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-gradient-to-r from-primary-600 to-secondary-500 rounded-2xl p-5 text-white flex items-center justify-between gap-4"
      >
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-white/20 flex items-center justify-center">
            <Sparkles size={22} className="text-white" />
          </div>
          <div>
            <p className="text-blue-100 text-sm font-medium">Total potential monthly benefits</p>
            <p className="text-3xl font-extrabold font-mono">
              {formatCurrency(totalMonthly)}
              <span className="text-lg font-medium text-blue-200">/month</span>
            </p>
          </div>
        </div>
        <div className="hidden sm:flex items-center gap-3">
          <div className="text-center">
            <p className="text-2xl font-extrabold">{MOCK_BENEFITS.filter((b) => b.eligible).length}</p>
            <p className="text-xs text-blue-200">Eligible programs</p>
          </div>
          <div className="w-px h-10 bg-white/20" />
          <div className="text-center">
            <p className="text-2xl font-extrabold">{MOCK_BENEFITS.length}</p>
            <p className="text-xs text-blue-200">Total checked</p>
          </div>
        </div>
      </motion.div>

      {/* Filters */}
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex gap-2">
          {[
            { key: "all" as FilterType, label: "All programs" },
            { key: "eligible" as FilterType, label: "Eligible" },
            { key: "review" as FilterType, label: "Needs review" },
          ].map(({ key, label }) => (
            <button
              key={key}
              onClick={() => setFilter(key)}
              className={cn(
                "px-3.5 py-1.5 rounded-xl text-sm font-medium transition-all duration-150",
                filter === key
                  ? "bg-primary text-white shadow-primary"
                  : "bg-surface border border-border text-content-secondary hover:border-primary-300 hover:text-primary"
              )}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <SortAsc size={14} className="text-content-tertiary" />
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as SortType)}
            className="text-sm text-content-secondary bg-surface border border-border rounded-xl px-3 py-1.5 outline-none focus:border-primary-400"
          >
            <option value="confidence">Sort by confidence</option>
            <option value="benefit">Sort by benefit amount</option>
            <option value="name">Sort by name</option>
          </select>
        </div>
      </div>

      {/* Grid */}
      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4"
      >
        {filtered.map((benefit) => (
          <BenefitProgramCard key={benefit.id} benefit={benefit} />
        ))}
      </motion.div>
    </div>
  );
}

function BenefitProgramCard({ benefit }: { benefit: BenefitCard }) {
  return (
    <motion.div
      variants={staggerItem}
      whileHover={{ y: -3 }}
      transition={{ type: "spring", stiffness: 400, damping: 25 }}
      className={cn(
        "relative bg-surface rounded-2xl border shadow-card overflow-hidden cursor-pointer group",
        "hover:shadow-card-hover transition-shadow duration-300",
        benefit.eligible ? "border-border/60" : "border-border/40 opacity-80"
      )}
    >
      {/* Eligible ribbon */}
      {benefit.eligible && (
        <div className="absolute top-0 right-0 w-0 h-0 border-l-[40px] border-l-transparent border-t-[40px] border-t-success overflow-hidden">
          <CheckCircle2
            size={12}
            className="absolute -top-9 -left-2 text-white"
          />
        </div>
      )}

      <div className="p-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 mb-3">
          <div>
            <div className="flex items-center gap-2 mb-1 flex-wrap">
              <span className="text-xs font-bold text-content-disabled uppercase tracking-wider">
                {benefit.programCode}
              </span>
              <Badge variant={benefit.level === "federal" ? "primary" : "secondary"} className="text-2xs">
                {benefit.level}
              </Badge>
            </div>
            <h3 className="text-sm font-semibold text-content-primary leading-tight">
              {benefit.programName}
            </h3>
            <p className="text-2xs text-content-tertiary mt-0.5">{benefit.agency}</p>
          </div>
          <Badge
            variant={benefit.eligible ? "success" : "neutral"}
            dot
            className="flex-shrink-0"
          >
            {benefit.eligible ? "Eligible" : "Ineligible"}
          </Badge>
        </div>

        {/* Description */}
        <p className="text-xs text-content-secondary leading-relaxed mb-3">{benefit.description}</p>

        {/* Monthly benefit */}
        {benefit.estimatedMonthlyBenefit && (
          <div className="flex items-center gap-1.5 mb-3">
            <DollarSign size={13} className="text-success-dark" />
            <span className="text-sm font-bold text-success-dark font-mono">
              {formatCurrency(benefit.estimatedMonthlyBenefit)}/month
            </span>
          </div>
        )}

        {/* Confidence */}
        <div className="mb-3">
          <ConfidenceMeter score={benefit.confidence} size="sm" />
        </div>

        {/* Deadline */}
        {benefit.deadline && (
          <div className="flex items-center gap-1.5 mb-3">
            <Clock size={12} className="text-warning-dark" />
            <span className="text-xs text-warning-dark font-medium">{benefit.deadline}</span>
          </div>
        )}

        {/* Documents */}
        <div className="flex items-center gap-1 mb-4">
          <FileText size={11} className="text-content-tertiary" />
          <span className="text-2xs text-content-tertiary">
            {benefit.requiredDocuments.length} docs needed
          </span>
        </div>

        {/* CTA */}
        {benefit.eligible ? (
          <Link href="/applications" className="w-full flex items-center justify-center gap-1.5 bg-primary text-white text-xs font-semibold py-2.5 rounded-xl shadow-primary hover:bg-primary-700 hover:shadow-primary-lg transition-all duration-200 group">
            Apply Now
            <ArrowRight size={13} className="group-hover:translate-x-0.5 transition-transform" />
          </Link>
        ) : (
          <Link href="/eligibility" className="w-full flex items-center justify-center gap-1.5 text-content-tertiary text-xs font-medium py-2.5 rounded-xl border border-border hover:bg-background transition-colors">
            See why not eligible
          </Link>
        )}
      </div>
    </motion.div>
  );
}
