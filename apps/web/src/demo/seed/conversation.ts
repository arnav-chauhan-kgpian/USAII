/**
 * Scripted AI intake conversation.
 *
 * The AI extracts profile fields incrementally — each turn surfaces
 * 1-3 fields that animate into the live profile card on the right.
 */

import { SARAH_INTRO_MESSAGE, SARAH_PROFILE } from "./sarah";

export interface ConversationTurn {
  id: string;
  role: "user" | "ai";
  content: string;
  // Fields the AI extracts on this turn (animate into profile)
  extracts?: Array<{ field: keyof typeof SARAH_PROFILE; label: string }>;
  // Optional inline display: confidence, source chip
  confidence?: number;
  delayMs?: number;
}

export const CONVERSATION: ConversationTurn[] = [
  {
    id: "ai_greeting",
    role: "ai",
    content:
      "Hi! I'm your AI case worker. I'll help you find every public benefit you qualify for — " +
      "and walk you through actually getting them. Everything you share is private and free. " +
      "To get started, can you tell me a bit about your situation?",
    confidence: 0.98,
  },
  {
    id: "user_intro",
    role: "user",
    content: SARAH_INTRO_MESSAGE,
  },
  {
    id: "ai_extract_1",
    role: "ai",
    content:
      "Thank you for sharing that. That's a lot to carry — and you're doing the right thing by " +
      "looking for help. I've started building your profile from what you told me. Can I ask how " +
      "old your children are?",
    extracts: [
      { field: "stateOfResidence", label: "State: Texas" },
      { field: "householdSize", label: "Household: 3 people" },
      { field: "numberOfChildren", label: "Children: 2" },
      { field: "incomeType", label: "Income type: Employed (part-time)" },
      { field: "annualIncome", label: "Annual income: ~$28,000" },
    ],
    confidence: 0.93,
  },
  {
    id: "user_kids",
    role: "user",
    content: "Emma is 6 — she just started kindergarten. Lucas is 4 and needs daycare during my shifts.",
  },
  {
    id: "ai_extract_2",
    role: "ai",
    content:
      "That helps — childcare programs are some of the most impactful benefits for families like yours. " +
      "Are you a US citizen, and how long have you lived in Texas?",
    extracts: [
      { field: "hasChildren", label: "Children: confirmed" },
      { field: "employmentStatus", label: "Working hours: 28/week" },
    ],
    confidence: 0.95,
  },
  {
    id: "user_citizenship",
    role: "user",
    content:
      "Yes, I'm a US citizen — born in Texas. Been at my current address for over a year. I rent.",
  },
  {
    id: "ai_extract_3",
    role: "ai",
    content:
      "Perfect, that gives me enough to check your eligibility across every federal and Texas benefit program. " +
      "Let me run the analysis — give me a moment…",
    extracts: [
      { field: "citizenshipStatus", label: "Citizenship: US Citizen" },
      { field: "housingStatus", label: "Housing: Rented" },
      { field: "age", label: "Age: 29" },
    ],
    confidence: 0.97,
  },
  {
    id: "ai_analysis_complete",
    role: "ai",
    content:
      "Done — I found **4 programs** you likely qualify for, worth about **$1,616/month** in benefits " +
      "plus free healthcare for your kids. Here's what I found:",
    confidence: 0.91,
  },
];

// Fields ordered by reveal sequence — used by the live profile builder
export const PROFILE_REVEAL_ORDER: Array<{
  field: keyof typeof SARAH_PROFILE;
  label: string;
  value: string;
  icon: string;
  group: "identity" | "household" | "financial" | "status";
}> = [
  { field: "stateOfResidence", label: "State", value: "Texas", icon: "MapPin", group: "identity" },
  { field: "age", label: "Age", value: "29", icon: "Calendar", group: "identity" },
  { field: "householdSize", label: "Household size", value: "3 people", icon: "Users", group: "household" },
  { field: "numberOfChildren", label: "Children", value: "2 (ages 4, 6)", icon: "Baby", group: "household" },
  { field: "incomeType", label: "Employment", value: "Part-time retail", icon: "Briefcase", group: "financial" },
  { field: "annualIncome", label: "Annual income", value: "$28,000", icon: "DollarSign", group: "financial" },
  { field: "citizenshipStatus", label: "Citizenship", value: "US Citizen", icon: "Shield", group: "status" },
  { field: "housingStatus", label: "Housing", value: "Rented apartment", icon: "Home", group: "status" },
];
