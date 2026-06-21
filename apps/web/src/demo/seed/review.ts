/**
 * Human review demo data — Maria Santos approves Sarah's Section 8 case.
 */

export const DEMO_REVIEWER = {
  userId: "u_maria_santos",
  name: "Maria Santos",
  title: "Senior Case Worker",
  initials: "MS",
  location: "Austin Housing Authority",
  yearsOfService: 8,
  skills: ["housing_specialist", "senior", "snap_specialist"],
  qualityScore: 0.97,
  decisionsToday: 12,
  averageDecisionMinutes: 8,
};

export const DEMO_CASE = {
  caseId: "case_section8_sarah",
  tier: "soft_review" as const,
  priority: "medium" as const,
  programCode: "SECTION8",
  programName: "Housing Choice Voucher (Section 8)",
  aiConfidence: 0.68,
  aiVerdict: "partially_eligible",
  aiRecommendation: "approve",
  aiRecommendationRationale:
    "All hard requirements met. Income at 33% AMI is just outside the 30% AMI priority threshold " +
    "but well inside the 50% AMI eligibility ceiling. Recommend approval for standard voucher queue.",
  reasons: ["borderline_income"],
  slaHours: 24,
  hoursRemaining: 18,
  sla_status: "ok" as const,
  oneParagraphSummary:
    "Sarah Johnson, 29, single mother of 2 in Austin, TX. Working part-time at $28,000/year " +
    "(33% AMI). All Section 8 hard requirements met; falls just outside the 30% AMI priority " +
    "threshold ($26,250). AI recommends approval for standard queue with optional priority review.",
};

export const REVIEWER_ACTION = {
  action: "approve" as const,
  agreedWithAi: true,
  reviewerNotes:
    "Income verified via pay stub ($28,000 annualized). Family composition confirmed. " +
    "Adding to standard voucher queue. Sarah is well-positioned for the next opening. " +
    "Recommended also enrolling in Family Self-Sufficiency program for the priority points.",
  timeSpentSeconds: 247,
  citedRules: ["SECTION8_INCOME_VLI", "SECTION8_CITIZENSHIP"],
};

// Animated steps of the reviewer dashboard interaction
export const REVIEWER_ANIMATION_STEPS = [
  { label: "Case arrives in queue", delayMs: 0, icon: "Inbox" },
  { label: "Maria opens the case", delayMs: 800, icon: "FolderOpen" },
  { label: "Reviews AI summary", delayMs: 1700, icon: "FileText" },
  { label: "Verifies pay stub", delayMs: 2700, icon: "CheckCircle2" },
  { label: "Cross-checks income vs AMI", delayMs: 3800, icon: "Calculator" },
  { label: "Approves application", delayMs: 5000, icon: "Award" },
];
