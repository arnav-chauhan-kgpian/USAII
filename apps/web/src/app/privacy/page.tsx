import React from "react";
import Link from "next/link";
import { Shield, ArrowLeft } from "lucide-react";

export const metadata = { title: "Privacy Policy — Sentinel" };

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-background">
      <header className="border-b border-border/60 bg-surface">
        <div className="max-w-3xl mx-auto px-6 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-blue-teal flex items-center justify-center">
              <Shield size={15} className="text-white" />
            </div>
            <span className="font-extrabold text-content-primary">Sentinel</span>
          </Link>
          <Link href="/" className="inline-flex items-center gap-1.5 text-sm text-content-secondary hover:text-content-primary">
            <ArrowLeft size={14} /> Home
          </Link>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-6 py-12 prose prose-slate">
        <h1 className="text-4xl font-extrabold text-content-primary">Privacy Policy</h1>
        <p className="text-content-tertiary">Last updated: June 2026 · Hackathon demonstration project</p>

        <Section title="What we collect">
          Sentinel collects only the information you provide to check benefit
          eligibility — household size, income range, citizenship status, and similar
          fields. We never ask for your Social Security Number to run an assessment.
        </Section>
        <Section title="How we use it">
          Your information is used solely to evaluate eligibility against public benefit
          rules and to generate plain-language explanations. Eligibility decisions are
          made by a deterministic rule engine; an LLM only writes the explanation.
        </Section>
        <Section title="What we never do">
          We do not sell your data, share it with advertisers, or use it to train models.
          Sensitive fields (SSN, signatures, bank account numbers) are never auto-filled
          and are on a permanent blocklist.
        </Section>
        <Section title="Audit & transparency">
          Every eligibility decision is recorded in a tamper-evident audit log with a
          SHA-256 checksum, so any decision can be reviewed and verified.
        </Section>
        <Section title="Contact">
          This is a demonstration built for the USAII Global AI Hackathon and is not
          affiliated with any government agency.
        </Section>
      </main>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="mt-8">
      <h2 className="text-xl font-bold text-content-primary mb-2">{title}</h2>
      <p className="text-content-secondary leading-relaxed">{children}</p>
    </div>
  );
}
