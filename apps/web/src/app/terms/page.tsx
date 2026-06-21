import React from "react";
import Link from "next/link";
import { Shield, ArrowLeft } from "lucide-react";

export const metadata = { title: "Terms of Service — Sentinel" };

export default function TermsPage() {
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

      <main className="max-w-3xl mx-auto px-6 py-12">
        <h1 className="text-4xl font-extrabold text-content-primary">Terms of Service</h1>
        <p className="text-content-tertiary mt-1">Last updated: June 2026 · Hackathon demonstration project</p>

        <Section title="Acceptance">
          By using Sentinel you agree to these terms. This is a demonstration
          application built for the USAII Global AI Hackathon.
        </Section>
        <Section title="Not legal or eligibility advice">
          Eligibility estimates are informational and based on seeded public benefit
          rules. They are not an official determination. Final eligibility is decided by
          the administering government agency.
        </Section>
        <Section title="No government affiliation">
          Sentinel is not affiliated with, endorsed by, or operated by any
          federal or state government agency.
        </Section>
        <Section title="Acceptable use">
          Do not submit another person&apos;s information without consent, and do not use
          the service to attempt fraud against any benefit program.
        </Section>
        <Section title="Limitation of liability">
          The service is provided &quot;as is&quot; without warranties. The authors are not
          liable for decisions made based on its output.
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
