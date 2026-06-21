/**
 * Scripted document uploads + OCR-extracted fields.
 *
 * The demo plays back these extractions with a scanning animation —
 * each field reveals one-by-one with a confidence score.
 */

export interface DemoDocument {
  documentType: string;
  label: string;
  filename: string;
  fileSizeKb: number;
  iconName: string;
  // Mocked image (data URL or placeholder)
  thumbnailColor: string;

  // OCR steps (animate in order)
  ocrText: string;
  extractedFields: Array<{
    label: string;
    value: string;
    confidence: number;
    revealDelayMs: number;
  }>;

  // Final state
  classifierConfidence: number;
  overallConfidence: number;
  verificationStatus: "verified" | "needs_review" | "rejected";
  verificationFindings: string[];
}

export const DEMO_DOCUMENTS: DemoDocument[] = [
  // ─── Driver's License ──────────────────────────────────────────────────────
  {
    documentType: "drivers_license",
    label: "Driver's License",
    filename: "drivers_license_sarah.jpg",
    fileSizeKb: 412,
    iconName: "CreditCard",
    thumbnailColor: "linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%)",
    ocrText:
      "TEXAS DRIVER LICENSE\nJOHNSON, SARAH M\nDOB 04/12/1995\n1247 OAK PARK LN APT 3B\nAUSTIN, TX 78704\nDL# 12345678  EXP 04/12/2028",
    extractedFields: [
      { label: "Full Name", value: "Sarah M. Johnson", confidence: 0.98, revealDelayMs: 600 },
      { label: "Date of Birth", value: "April 12, 1995", confidence: 0.97, revealDelayMs: 900 },
      { label: "Address", value: "1247 Oak Park Ln Apt 3B, Austin, TX 78704", confidence: 0.95, revealDelayMs: 1200 },
      { label: "License Number", value: "12345678", confidence: 0.99, revealDelayMs: 1500 },
      { label: "Expiry Date", value: "April 12, 2028", confidence: 0.99, revealDelayMs: 1800 },
    ],
    classifierConfidence: 0.99,
    overallConfidence: 0.97,
    verificationStatus: "verified",
    verificationFindings: ["Valid (expires 2028)", "Matches profile"],
  },

  // ─── Pay Stub ──────────────────────────────────────────────────────────────
  {
    documentType: "pay_stub",
    label: "Pay Stub",
    filename: "paystub_jan15_2025.pdf",
    fileSizeKb: 218,
    iconName: "FileText",
    thumbnailColor: "linear-gradient(135deg, #14B8A6 0%, #0D9488 100%)",
    ocrText:
      "BRIGHT STAR RETAIL\nEmployee: Sarah Johnson  ID: 4082\nPay Period: 01/01/2025 - 01/15/2025\nHours: 56.0  Rate: $19.23/hr\nGROSS PAY: $1,076.88\nFed Tax: -$94.21  FICA: -$82.38\nNET PAY: $900.29\nYTD Gross: $1,076.88",
    extractedFields: [
      { label: "Employer", value: "Bright Star Retail", confidence: 0.97, revealDelayMs: 500 },
      { label: "Pay Period", value: "Jan 1 – Jan 15, 2025", confidence: 0.96, revealDelayMs: 800 },
      { label: "Hours Worked", value: "56.0 (28/week)", confidence: 0.95, revealDelayMs: 1100 },
      { label: "Hourly Rate", value: "$19.23/hr", confidence: 0.96, revealDelayMs: 1400 },
      { label: "Gross Pay (biweekly)", value: "$1,076.88", confidence: 0.98, revealDelayMs: 1700 },
      { label: "Annualized Income", value: "≈ $28,000", confidence: 0.91, revealDelayMs: 2000 },
    ],
    classifierConfidence: 0.97,
    overallConfidence: 0.94,
    verificationStatus: "verified",
    verificationFindings: ["Income confirms profile ($28k)", "Issued within 30-day window"],
  },

  // ─── Bank Statement ────────────────────────────────────────────────────────
  {
    documentType: "bank_statement",
    label: "Bank Statement",
    filename: "wells_fargo_dec2026.pdf",
    fileSizeKb: 689,
    iconName: "Wallet",
    thumbnailColor: "linear-gradient(135deg, #EF4444 0%, #B91C1C 100%)",
    ocrText:
      "WELLS FARGO BANK\nAccount Statement\nSarah M Johnson\n1247 Oak Park Ln Apt 3B\nAustin, TX 78704\nAccount: ****4892\nStatement Period: 12/01/24 – 12/31/24\nBeginning Balance: $1,247.31\nEnding Balance: $850.42\nDeposits: $2,153.76  Withdrawals: $2,550.65",
    extractedFields: [
      { label: "Account Holder", value: "Sarah M. Johnson", confidence: 0.97, revealDelayMs: 500 },
      { label: "Bank", value: "Wells Fargo", confidence: 0.99, revealDelayMs: 800 },
      { label: "Account (last 4)", value: "****4892", confidence: 0.96, revealDelayMs: 1100 },
      { label: "Ending Balance", value: "$850.42", confidence: 0.94, revealDelayMs: 1400 },
      { label: "Statement Period", value: "December 2026", confidence: 0.98, revealDelayMs: 1700 },
    ],
    classifierConfidence: 0.96,
    overallConfidence: 0.93,
    verificationStatus: "verified",
    verificationFindings: ["Within 60-day window", "Below SNAP asset threshold ($2,750)"],
  },
];

// Document the demo PROMPTS Sarah to upload (but she doesn't yet)
export const MISSING_DOCUMENTS = [
  {
    documentType: "utility_bill",
    label: "Utility Bill",
    examples: "Electric, gas, or water bill (last 60 days)",
    requiredFor: ["SNAP", "Section 8"],
    estimatedMinutes: 2,
    icon: "Zap",
  },
];
