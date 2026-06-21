/**
 * Sarah's eligibility results — deterministic for the demo.
 *
 * Total monthly benefits: $1,616
 *   SNAP                   $740/mo  (94% confidence — auto-approve)
 *   Medicaid               $0       (92% confidence — free coverage)
 *   CCDF Child Care        $876/mo  (89% confidence — auto-approve)
 *   Section 8 Housing      $0       (78% confidence — soft review)
 */

export interface EligibilityResult {
  programCode: string;
  programName: string;
  agency: string;
  eligible: boolean;
  confidence: number;
  estimatedMonthlyBenefit: number | null;
  benefitDisplay: string;
  reasoning: string;
  oneLine: string;
  requiresHumanReview: boolean;
  reviewReason: string | null;
  rulesMatched: Array<{
    ruleCode: string;
    description: string;
    citation: string;
    actualValue: string;
    threshold: string;
    passed: boolean;
  }>;
  requiredDocuments: string[];
  applicationDeadline: string;
  typicalProcessingDays: number;
  alternativeNames: string[];
  iconColor: "success" | "primary" | "secondary" | "warning";
}

export const ELIGIBILITY_RESULTS: EligibilityResult[] = [
  // ─── SNAP ──────────────────────────────────────────────────────────────────
  {
    programCode: "SNAP",
    programName: "Supplemental Nutrition Assistance Program",
    agency: "USDA Food and Nutrition Service",
    eligible: true,
    confidence: 0.94,
    estimatedMonthlyBenefit: 740,
    benefitDisplay: "$740/mo",
    oneLine: "You qualify for SNAP — about $740/month in food benefits.",
    reasoning:
      "Your household income of $28,000 for 3 people is at 108% of the Federal Poverty Level, " +
      "well below the 130% SNAP threshold. Your US citizenship and household composition also meet requirements.",
    requiresHumanReview: false,
    reviewReason: null,
    rulesMatched: [
      {
        ruleCode: "SNAP_GROSS_INCOME",
        description: "Gross income ≤ 130% Federal Poverty Level",
        citation: "7 CFR 273.9(a)",
        actualValue: "108% FPL",
        threshold: "130% FPL",
        passed: true,
      },
      {
        ruleCode: "SNAP_CITIZENSHIP",
        description: "US citizen or qualified non-citizen",
        citation: "7 CFR 273.4",
        actualValue: "US Citizen",
        threshold: "Qualified",
        passed: true,
      },
      {
        ruleCode: "SNAP_ASSETS",
        description: "Countable resources ≤ $2,750",
        citation: "7 CFR 273.8",
        actualValue: "$850",
        threshold: "$2,750",
        passed: true,
      },
    ],
    requiredDocuments: ["Driver's License", "Pay Stub", "Utility Bill", "Bank Statement"],
    applicationDeadline: "Rolling enrollment",
    typicalProcessingDays: 30,
    alternativeNames: ["Food Stamps", "EBT"],
    iconColor: "success",
  },

  // ─── Medicaid ──────────────────────────────────────────────────────────────
  {
    programCode: "MEDICAID",
    programName: "Medicaid (Texas)",
    agency: "Texas HHSC / CMS",
    eligible: true,
    confidence: 0.92,
    estimatedMonthlyBenefit: 0,
    benefitDisplay: "Free coverage",
    oneLine: "Your children qualify for full Medicaid coverage.",
    reasoning:
      "In Texas, children in households up to 198% FPL qualify for Medicaid. Emma (6) and Lucas (4) " +
      "are covered. Your own coverage is via CHIP-Perinatal alternatives — see CHIP card.",
    requiresHumanReview: false,
    reviewReason: null,
    rulesMatched: [
      {
        ruleCode: "MEDICAID_TX_CHILD_INCOME",
        description: "Texas Medicaid: Child eligibility ≤ 198% FPL",
        citation: "1 Tex. Admin. Code § 366.111",
        actualValue: "108% FPL",
        threshold: "198% FPL",
        passed: true,
      },
      {
        ruleCode: "MEDICAID_CITIZENSHIP",
        description: "US citizen or qualified non-citizen",
        citation: "42 CFR 435.406",
        actualValue: "US Citizen",
        threshold: "Qualified",
        passed: true,
      },
      {
        ruleCode: "MEDICAID_RESIDENCY",
        description: "Texas resident",
        citation: "42 CFR 435.403",
        actualValue: "Texas (14 months)",
        threshold: "Texas resident",
        passed: true,
      },
    ],
    requiredDocuments: ["Birth Certificates (children)", "Driver's License", "Pay Stub"],
    applicationDeadline: "Rolling enrollment",
    typicalProcessingDays: 45,
    alternativeNames: ["Texas Medicaid"],
    iconColor: "primary",
  },

  // ─── CCDF ──────────────────────────────────────────────────────────────────
  {
    programCode: "CCDF",
    programName: "Child Care Assistance (CCDF)",
    agency: "Texas Workforce Commission",
    eligible: true,
    confidence: 0.89,
    estimatedMonthlyBenefit: 876,
    benefitDisplay: "$876/mo",
    oneLine: "Child care subsidy for both kids while you work.",
    reasoning:
      "Working parents below 85% State Median Income qualify. You work 28 hours/week which meets the " +
      "minimum activity requirement. Emma (6, before/after-school) and Lucas (4, full-day care) are both covered.",
    requiresHumanReview: false,
    reviewReason: null,
    rulesMatched: [
      {
        ruleCode: "CCDF_INCOME",
        description: "Family income ≤ 85% State Median Income",
        citation: "45 CFR 98.20(a)(2)",
        actualValue: "62% SMI",
        threshold: "85% SMI",
        passed: true,
      },
      {
        ruleCode: "CCDF_PARENT_ACTIVITY",
        description: "Parent working, in school, or training",
        citation: "45 CFR 98.20(a)(1)",
        actualValue: "28 hrs/week employed",
        threshold: "Working / in school",
        passed: true,
      },
      {
        ruleCode: "CCDF_CHILD_AGE",
        description: "Child under age 13",
        citation: "45 CFR 98.20(a)(3)",
        actualValue: "Ages 4, 6",
        threshold: "< 13 years",
        passed: true,
      },
    ],
    requiredDocuments: ["Pay Stub", "Children's Birth Certificates", "Driver's License"],
    applicationDeadline: "Apply ASAP (waitlist exists)",
    typicalProcessingDays: 45,
    alternativeNames: ["Child Care Subsidy", "CCAP"],
    iconColor: "secondary",
  },

  // ─── Section 8 — borderline, triggers human review ─────────────────────────
  {
    programCode: "SECTION8",
    programName: "Housing Choice Voucher (Section 8)",
    agency: "Austin HACA / HUD",
    eligible: true,
    confidence: 0.68,
    estimatedMonthlyBenefit: 0,
    benefitDisplay: "Rent assistance",
    oneLine: "May qualify — income is just inside the limit. Reviewer to confirm.",
    reasoning:
      "Austin's HACA caps Very Low Income for a 3-person household at $43,750/yr (50% AMI). At $28,000 " +
      "you're well within that range. The borderline is at the 30% AMI threshold ($26,250) for priority " +
      "voucher allocation — a case worker will confirm whether you qualify for the priority queue.",
    requiresHumanReview: true,
    reviewReason:
      "Income falls within 7% of the 30% AMI priority threshold ($26,250). A reviewer will confirm priority status.",
    rulesMatched: [
      {
        ruleCode: "SECTION8_INCOME_VLI",
        description: "Income ≤ 50% Area Median Income (Very Low Income)",
        citation: "24 CFR 5.603",
        actualValue: "$28,000 / 33% AMI",
        threshold: "≤ $43,750 / 50% AMI",
        passed: true,
      },
      {
        ruleCode: "SECTION8_CITIZENSHIP",
        description: "All family members US citizen or eligible non-citizen",
        citation: "24 CFR 5.500",
        actualValue: "US Citizens",
        threshold: "Eligible",
        passed: true,
      },
      {
        ruleCode: "SECTION8_PRIORITY_ELI",
        description: "Priority for households ≤ 30% AMI (Extremely Low Income)",
        citation: "24 CFR 982.201(b)(2)",
        actualValue: "$28,000 / 33% AMI",
        threshold: "≤ $26,250 / 30% AMI",
        passed: false,
      },
    ],
    requiredDocuments: ["Pay Stub", "Driver's License", "Birth Certificates", "Bank Statement"],
    applicationDeadline: "Waitlist — opens periodically",
    typicalProcessingDays: 730,
    alternativeNames: ["Section 8", "HCV"],
    iconColor: "warning",
  },
];

export const TOTAL_MONTHLY_BENEFITS =
  ELIGIBILITY_RESULTS.reduce((sum, r) => sum + (r.estimatedMonthlyBenefit ?? 0), 0);

export const TOTAL_ANNUAL_BENEFITS = TOTAL_MONTHLY_BENEFITS * 12;

export const ELIGIBLE_COUNT = ELIGIBILITY_RESULTS.filter((r) => r.eligible).length;

export const ELIGIBILITY_HEADLINE_VALUE = "$1,616+";  // Section 8 + Medicaid have additional value
