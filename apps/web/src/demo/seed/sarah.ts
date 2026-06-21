/**
 * Sarah Johnson — the demo's main character.
 *
 * Single mother, 29, Texas, 2 kids, part-time retail, $28k/year.
 * Designed to qualify for SNAP + Medicaid + CCDF (high confidence)
 * and Section 8 (borderline → triggers human review for the demo).
 */

export const SARAH_PROFILE = {
  citizenId: "sarah_demo_001",
  firstName: "Sarah",
  lastName: "Johnson",
  age: 29,
  dateOfBirth: "1995-04-12",
  gender: "female",

  // Geography
  stateOfResidence: "TX",
  city: "Austin",
  zipCode: "78704",
  county: "Travis",
  addressLine1: "1247 Oak Park Lane, Apt 3B",

  // Household
  householdSize: 3,
  maritalStatus: "single",
  numberOfChildren: 2,
  hasChildren: true,
  isPregnant: false,
  children: [
    { firstName: "Emma", age: 6, gender: "female" },
    { firstName: "Lucas", age: 4, gender: "male" },
  ],

  // Financial
  annualIncome: 28000,
  monthlyIncome: 2333,
  incomeType: "employed",
  employer: "Bright Star Retail",
  position: "Sales Associate",
  hoursPerWeek: 28,
  assetValue: 850,

  // Status
  employmentStatus: "part_time_employed",
  isStudent: false,
  isVeteran: false,
  isDisabled: false,
  citizenshipStatus: "us_citizen",

  // Housing
  housingStatus: "rented",
  monthlyRent: 1150,
  monthsAtCurrentAddress: 14,

  // Concerns (drives demo narrative)
  concerns: [
    "food insecurity",
    "healthcare costs for kids",
    "childcare expenses",
    "rent stretches budget",
  ],

  // Confidence
  profileCompletenessPct: 96,
  confidenceScore: 0.94,
} as const;

export const SARAH_INTRO_MESSAGE =
  "I'm a single mother living in Texas with two children. I work part-time at a retail store " +
  "making about $28,000 a year. We're getting by but it's tight — food is the hardest. " +
  "I'm not sure what help is available for us.";

export const SARAH_ADDITIONAL_FACTS = [
  "Emma just started kindergarten",
  "Lucas needs daycare during work hours",
  "Last winter the heating bill ate the food budget",
];
