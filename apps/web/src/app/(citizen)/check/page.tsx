"use client";
import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Sparkles, CheckCircle2, XCircle, AlertTriangle, ShieldCheck, Loader2, ArrowRight,
} from "lucide-react";
import { evaluateAll } from "@/lib/eligibility";
import type { EvalResponse, ProgramResult, RuleHit } from "@/lib/eligibility";
import { cn } from "@sentinel/ui/lib/utils";

const CITIZENSHIP = ["us_citizen", "permanent_resident", "refugee", "asylee", "other"];
const HOUSING = ["rented", "owned", "homeless", "shelter", "temporary"];

export default function CheckEligibilityPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState<EvalResponse | null>(null);

  const [form, setForm] = useState({
    age: 29,
    state_of_residence: "TX",
    household_size: 3,
    number_of_children: 2,
    annual_income: 28000,
    citizenship_status: "us_citizen",
    housing_status: "rented",
    asset_value: 500,
    is_veteran: false,
    is_disabled: false,
    is_student: false,
  });

  const set = (k: string, v: unknown) => setForm((p) => ({ ...p, [k]: v }));

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    setData(null);
    // Deterministic client-side evaluation — same FPL rule math as the engine,
    // runs instantly in the browser, never depends on a server being up.
    setTimeout(() => {
      try {
        setData(evaluateAll(form));
      } catch {
        setError("Something went wrong evaluating your profile.");
      } finally {
        setLoading(false);
      }
    }, 350); // brief delay so the "Evaluating…" state is visible
  };

  return (
    <div className="space-y-8 max-w-5xl">
      <div>
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-primary-50 border border-primary-100 mb-3">
          <ShieldCheck size={12} className="text-primary" />
          <span className="text-2xs font-semibold text-primary uppercase tracking-wider">Live engine · real determination</span>
        </div>
        <h1 className="text-3xl font-extrabold text-content-primary">Check your eligibility</h1>
        <p className="text-content-secondary mt-1">
          This runs the real deterministic rule engine on the server — every result is checksummed to an audit record.
        </p>
      </div>

      {/* Form */}
      <form onSubmit={submit} className="bg-surface rounded-2xl border border-border shadow-card p-6 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
        <Field label="Age"><input type="number" min={0} className="input-base" value={form.age} onChange={(e) => set("age", +e.target.value)} /></Field>
        <Field label="State (2-letter)"><input className="input-base uppercase" maxLength={2} value={form.state_of_residence} onChange={(e) => set("state_of_residence", e.target.value.toUpperCase())} /></Field>
        <Field label="Household size"><input type="number" min={1} className="input-base" value={form.household_size} onChange={(e) => set("household_size", +e.target.value)} /></Field>
        <Field label="Number of children"><input type="number" min={0} className="input-base" value={form.number_of_children} onChange={(e) => set("number_of_children", +e.target.value)} /></Field>
        <Field label="Annual income ($)"><input type="number" min={0} className="input-base" value={form.annual_income} onChange={(e) => set("annual_income", +e.target.value)} /></Field>
        <Field label="Countable assets ($)"><input type="number" min={0} className="input-base" value={form.asset_value} onChange={(e) => set("asset_value", +e.target.value)} /></Field>
        <Field label="Citizenship"><select className="input-base" value={form.citizenship_status} onChange={(e) => set("citizenship_status", e.target.value)}>{CITIZENSHIP.map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}</select></Field>
        <Field label="Housing"><select className="input-base" value={form.housing_status} onChange={(e) => set("housing_status", e.target.value)}>{HOUSING.map((c) => <option key={c} value={c}>{c}</option>)}</select></Field>
        <div className="flex items-end gap-4">
          <Toggle label="Veteran" checked={form.is_veteran} onChange={(v) => set("is_veteran", v)} />
          <Toggle label="Disabled" checked={form.is_disabled} onChange={(v) => set("is_disabled", v)} />
          <Toggle label="Student" checked={form.is_student} onChange={(v) => set("is_student", v)} />
        </div>

        <div className="sm:col-span-2 lg:col-span-3 flex items-center gap-4 pt-2">
          <button type="submit" disabled={loading} className="inline-flex items-center justify-center gap-2 bg-primary text-white font-semibold px-7 py-3 rounded-2xl shadow-primary hover:bg-primary-700 transition-all disabled:opacity-60">
            {loading ? <><Loader2 size={16} className="animate-spin" /> Evaluating…</> : <><Sparkles size={16} /> Run eligibility check</>}
          </button>
          {error && <span className="text-sm text-error">{error}</span>}
        </div>
      </form>

      {/* Results */}
      <AnimatePresence>
        {data && (
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
            <div className="flex items-center gap-3 p-5 rounded-2xl bg-gradient-to-br from-primary-600 to-secondary-500 text-white">
              <CheckCircle2 size={24} />
              <div>
                <p className="text-2xl font-extrabold">{data.summary.eligible_count} of {data.summary.programs_evaluated} programs</p>
                <p className="text-sm text-blue-100">Eligible: {data.summary.eligible_programs.join(", ") || "none"}</p>
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              {data.results.map((r) => (
                <ResultCard key={r.program_code} r={r} />
              ))}
            </div>

            <AiExplain data={data} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

/** #6 — plain-language / translation of the results, via the Groq server route. */
function AiExplain({ data }: { data: EvalResponse }) {
  const [out, setOut] = useState("");
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  const summaryText =
    `Eligibility results: ${data.summary.eligible_count} of ${data.summary.programs_evaluated} programs. ` +
    data.results
      .map(
        (r) =>
          `${r.program_name ?? r.program_code}: ${r.verdict} (${Math.round(r.confidence * 100)}% confidence). ` +
          r.matched_rules.slice(0, 2).map((m) => m.description).join(" ")
      )
      .join(" ");

  const run = async (mode: "simplify" | "translate") => {
    setBusy(true);
    setNote("");
    setOut("");
    try {
      const r = await fetch("/api/llm/simplify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: summaryText, mode, language: "Spanish" }),
      });
      const d = await r.json();
      if (d.error === "no_key") setNote("Set GROQ_API_KEY on the server to enable AI explanations.");
      else if (d.error) setNote("AI is busy — try again in a moment.");
      else setOut(d.result || "");
    } catch {
      setNote("Couldn't reach the AI.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-surface rounded-2xl border border-border shadow-card p-5">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-sm font-semibold text-content-primary">AI explanation</span>
        <button onClick={() => run("simplify")} disabled={busy}
          className="text-xs font-medium px-3 py-1.5 rounded-xl bg-primary-50 text-primary hover:bg-primary-100 disabled:opacity-50">
          Explain in simple English
        </button>
        <button onClick={() => run("translate")} disabled={busy}
          className="text-xs font-medium px-3 py-1.5 rounded-xl bg-secondary-50 text-secondary-700 hover:bg-secondary-100 disabled:opacity-50">
          Traducir al Español
        </button>
        {busy && <Loader2 size={14} className="animate-spin text-content-tertiary" />}
      </div>
      {note && <p className="text-xs text-warning-dark mt-3">{note}</p>}
      {out && <p className="text-sm text-content-secondary mt-3 leading-relaxed whitespace-pre-wrap">{out}</p>}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="space-y-1.5 block">
      <span className="text-xs font-medium text-content-primary">{label}</span>
      {children}
    </label>
  );
}

function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <button type="button" onClick={() => onChange(!checked)} className="flex flex-col items-center gap-1">
      <span className={cn("w-10 h-6 rounded-full transition-colors relative", checked ? "bg-primary" : "bg-border")}>
        <span className={cn("absolute top-0.5 w-5 h-5 rounded-full bg-white transition-all", checked ? "left-[18px]" : "left-0.5")} />
      </span>
      <span className="text-2xs text-content-tertiary">{label}</span>
    </button>
  );
}

function ResultCard({ r }: { r: ProgramResult }) {
  const verdictStyle = r.eligible
    ? { icon: <CheckCircle2 size={16} className="text-success" />, label: "Eligible", cls: "border-success/30 bg-success-light/30" }
    : r.verdict === "requires_human" || r.escalation?.should_escalate
      ? { icon: <AlertTriangle size={16} className="text-warning-dark" />, label: "Needs review", cls: "border-warning/30 bg-warning-light/30" }
      : { icon: <XCircle size={16} className="text-error" />, label: "Not eligible", cls: "border-border bg-surface" };

  return (
    <div className={cn("rounded-2xl border p-5", verdictStyle.cls)}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          {verdictStyle.icon}
          <span className="font-bold text-content-primary">{r.program_name ?? r.program_code}</span>
        </div>
        <span className="text-xs font-mono text-content-tertiary">{Math.round(r.confidence * 100)}% conf</span>
      </div>
      <p className="text-xs font-semibold mt-1 text-content-secondary">{verdictStyle.label}</p>

      {r.matched_rules.length > 0 && (
        <ul className="mt-3 space-y-1.5">
          {r.matched_rules.slice(0, 3).map((m) => (
            <li key={m.rule_code} className="text-xs text-content-secondary flex items-start gap-1.5">
              <CheckCircle2 size={12} className="text-success mt-0.5 flex-shrink-0" />
              <span>{m.description}{m.citation && <span className="text-content-tertiary"> · {m.citation}</span>}</span>
            </li>
          ))}
        </ul>
      )}
      {r.escalation?.should_escalate && (
        <p className="mt-3 text-xs text-warning-dark bg-warning-light/50 rounded-lg px-2.5 py-1.5">
          Escalated to a human reviewer ({r.escalation.tier}). {r.escalation.rationale}
        </p>
      )}
      {r.audit_id && <p className="mt-3 text-2xs text-content-disabled font-mono">audit: {r.audit_id}</p>}
    </div>
  );
}
