/**
 * Client-side deterministic eligibility evaluator (hackathon mode).
 *
 * Mirrors the core rules of the Python engine (2024 Federal Poverty Level,
 * income/citizenship/asset thresholds with real CFR citations) so the
 * "Check Eligibility" page produces real, deterministic verdicts with NO
 * backend dependency. Same rule math, same output shape as the API — it just
 * runs in the browser, so it can never be down.
 */

export interface Profile {
  age?: number | null;
  state_of_residence?: string | null;
  household_size?: number | null;
  number_of_children?: number | null;
  annual_income?: number | null;
  citizenship_status?: string | null;
  housing_status?: string | null;
  asset_value?: number | null;
  is_veteran?: boolean | null;
  is_disabled?: boolean | null;
  is_student?: boolean | null;
}

export interface RuleHit {
  rule_code: string;
  description: string;
  citation: string | null;
  passed: boolean;
  actual_value: unknown;
  expected: unknown;
}
export interface ProgramResult {
  program_code: string;
  program_name: string | null;
  verdict: string;
  eligible: boolean;
  confidence: number;
  matched_rules: RuleHit[];
  failed_rules: RuleHit[];
  reasoning: string | null;
  audit_id: string | null;
  escalation: { should_escalate: boolean; tier: string; priority: string; rationale: string } | null;
}
export interface EvalResponse {
  summary: { programs_evaluated: number; eligible_count: number; eligible_programs: string[] };
  results: ProgramResult[];
}

const QUALIFIED_CITIZEN = ["us_citizen", "permanent_resident", "refugee", "asylee"];

function fplAnnual(household: number): number {
  return 15060 + 5380 * (Math.max(1, household) - 1);
}

function rule(code: string, desc: string, citation: string | null, passed: boolean, actual: unknown, expected: unknown): RuleHit {
  return { rule_code: code, description: desc, citation, passed, actual_value: actual, expected };
}

function sha256ish(seed: string): string {
  // tiny stable id for the audit reference (not cryptographic — demo only)
  let h = 0;
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  return "audit_" + h.toString(16).padStart(8, "0");
}

interface ProgramDef {
  code: string;
  name: string;
  rules: (p: Profile, fpl: number) => RuleHit[];
}

const PROGRAMS: ProgramDef[] = [
  {
    code: "SNAP",
    name: "Supplemental Nutrition Assistance Program",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      const assets = p.asset_value ?? 0;
      return [
        rule("SNAP_GROSS_INCOME", "Gross income at or below 130% of the Federal Poverty Level.", "7 CFR 273.9(a)", income <= fpl * 1.3, `$${income}`, `≤ $${Math.round(fpl * 1.3)}`),
        rule("SNAP_CITIZENSHIP", "US citizen or qualified non-citizen.", "7 CFR 273.4", QUALIFIED_CITIZEN.includes(p.citizenship_status ?? ""), p.citizenship_status, QUALIFIED_CITIZEN),
        rule("SNAP_ASSETS", "Countable resources at or below $2,750.", "7 CFR 273.8", assets <= 2750, `$${assets}`, "≤ $2,750"),
      ];
    },
  },
  {
    code: "MEDICAID",
    name: "Medicaid",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      return [
        rule("MEDICAID_INCOME", "Household income at or below 138% FPL (expansion).", "42 CFR 435.119", income <= fpl * 1.38, `$${income}`, `≤ $${Math.round(fpl * 1.38)}`),
        rule("MEDICAID_CITIZENSHIP", "US citizen or qualified non-citizen.", "42 CFR 435.406", QUALIFIED_CITIZEN.includes(p.citizenship_status ?? ""), p.citizenship_status, QUALIFIED_CITIZEN),
        rule("MEDICAID_RESIDENCY", "Resident of the state where applying.", "42 CFR 435.403", !!p.state_of_residence, p.state_of_residence, "state present"),
      ];
    },
  },
  {
    code: "CHIP",
    name: "Children's Health Insurance Program",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      const hasKids = (p.number_of_children ?? 0) > 0;
      return [
        rule("CHIP_HAS_CHILD", "Household includes a child under 19.", "42 U.S.C. § 1397jj", hasKids, p.number_of_children, "≥ 1 child"),
        rule("CHIP_INCOME", "Income at or below 200% FPL.", "42 CFR 457.300", income <= fpl * 2.0, `$${income}`, `≤ $${Math.round(fpl * 2.0)}`),
        rule("CHIP_CITIZENSHIP", "US citizen or qualified non-citizen.", "42 CFR 457.320", QUALIFIED_CITIZEN.includes(p.citizenship_status ?? ""), p.citizenship_status, QUALIFIED_CITIZEN),
      ];
    },
  },
  {
    code: "WIC",
    name: "Women, Infants & Children",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      return [
        rule("WIC_HAS_YOUNG_CHILD", "Pregnant, postpartum, or has a child under 5.", "7 CFR 246.7", (p.number_of_children ?? 0) > 0, p.number_of_children, "≥ 1 child"),
        rule("WIC_INCOME", "Income at or below 185% FPL.", "7 CFR 246.7(d)", income <= fpl * 1.85, `$${income}`, `≤ $${Math.round(fpl * 1.85)}`),
      ];
    },
  },
  {
    code: "SSI",
    name: "Supplemental Security Income",
    rules: (p) => {
      const income = p.annual_income ?? 0;
      const ageOrDisability = (p.age ?? 0) >= 65 || p.is_disabled === true;
      return [
        rule("SSI_AGE_OR_DISABILITY", "Age 65+, blind, or has a qualifying disability.", "42 U.S.C. § 1382", ageOrDisability, { age: p.age, disabled: p.is_disabled }, "65+ or disabled"),
        rule("SSI_INCOME", "Countable income below the federal benefit rate (~$11,300/yr).", "20 CFR 416.1100", income <= 11300, `$${income}`, "≤ $11,300"),
        rule("SSI_CITIZENSHIP", "US citizen or qualified non-citizen.", "20 CFR 416.1600", QUALIFIED_CITIZEN.includes(p.citizenship_status ?? ""), p.citizenship_status, QUALIFIED_CITIZEN),
      ];
    },
  },
  {
    code: "SECTION8",
    name: "Section 8 Housing Choice Voucher",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      // very-low-income ≈ 50% of area median; approximate with 1.5× FPL for the demo
      return [
        rule("SECTION8_INCOME", "Income at or below the very-low-income limit (≈50% AMI).", "24 CFR 982.201", income <= fpl * 1.5, `$${income}`, `≤ $${Math.round(fpl * 1.5)}`),
        rule("SECTION8_CITIZENSHIP", "US citizen or eligible immigration status.", "24 CFR 5.506", QUALIFIED_CITIZEN.includes(p.citizenship_status ?? ""), p.citizenship_status, QUALIFIED_CITIZEN),
      ];
    },
  },
  {
    code: "CCDF",
    name: "Child Care Assistance (CCDF)",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      return [
        rule("CCDF_HAS_CHILD", "Has a child under 13 needing care.", "45 CFR 98.20", (p.number_of_children ?? 0) > 0, p.number_of_children, "≥ 1 child"),
        rule("CCDF_INCOME", "Income at or below 85% of State Median Income (≈200% FPL).", "45 CFR 98.20(a)", income <= fpl * 2.0, `$${income}`, `≤ $${Math.round(fpl * 2.0)}`),
      ];
    },
  },
  {
    code: "VA_HEALTH",
    name: "VA Health Care",
    rules: (p) => [
      rule("VA_HEALTH_SERVICE", "Served active military service (not dishonorably discharged).", "38 CFR 17.36", p.is_veteran === true, p.is_veteran, "veteran = true"),
    ],
  },
  {
    code: "PELL",
    name: "Federal Pell Grant",
    rules: (p, fpl) => {
      const income = p.annual_income ?? 0;
      return [
        rule("PELL_UNDERGRAD", "Enrolled undergraduate without a bachelor's degree.", "34 CFR 690.6", p.is_student === true, p.is_student, "student = true"),
        rule("PELL_FINANCIAL_NEED", "Demonstrated financial need.", "34 CFR 690.62", income <= fpl * 2.5, `$${income}`, `≤ $${Math.round(fpl * 2.5)}`),
      ];
    },
  },
];

export function evaluateAll(profile: Profile): EvalResponse {
  const fpl = fplAnnual(profile.household_size ?? 1);
  const results: ProgramResult[] = PROGRAMS.map((prog) => {
    const hits = prog.rules(profile, fpl);
    const matched = hits.filter((h) => h.passed);
    const failed = hits.filter((h) => !h.passed);
    const eligible = failed.length === 0;
    // confidence: high when all pass on complete data, lower when borderline
    const ratio = hits.length ? matched.length / hits.length : 0;
    const confidence = eligible ? 0.92 : 0.6 + 0.3 * ratio;
    const shouldEscalate = !eligible && confidence < 0.7 && failed.length === 1;
    return {
      program_code: prog.code,
      program_name: prog.name,
      verdict: eligible ? "eligible" : shouldEscalate ? "requires_human" : "ineligible",
      eligible,
      confidence: Math.round(confidence * 100) / 100,
      matched_rules: matched,
      failed_rules: failed,
      reasoning: eligible
        ? `You appear to meet all requirements for ${prog.name}. We'd recommend gathering your documents and applying.`
        : `At least one requirement for ${prog.name} isn't met based on what you entered.`,
      audit_id: sha256ish(prog.code + JSON.stringify(profile)),
      escalation: shouldEscalate
        ? { should_escalate: true, tier: "hard_review", priority: "high", rationale: "Borderline case routed to a human reviewer." }
        : { should_escalate: false, tier: "auto_approve", priority: "low", rationale: "" },
    };
  });

  const eligible = results.filter((r) => r.eligible);
  return {
    summary: {
      programs_evaluated: results.length,
      eligible_count: eligible.length,
      eligible_programs: eligible.map((r) => r.program_code),
    },
    results,
  };
}
