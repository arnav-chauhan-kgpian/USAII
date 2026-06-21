"use client";
import { create } from "zustand";

export type DemoStep =
  | "intro"           // 1. Hero
  | "intake"          // 2. AI conversation
  | "eligibility"     // 3. Results
  | "explainability"  // 4. Why am I eligible
  | "documents"       // 5. Document upload + OCR
  | "review"          // 6. Human review
  | "celebration";    // 7. Approved

export const DEMO_STEPS: { id: DemoStep; label: string; icon: string }[] = [
  { id: "intro",           label: "Welcome",         icon: "Sparkles" },
  { id: "intake",          label: "AI Intake",       icon: "MessageSquare" },
  { id: "eligibility",     label: "Eligibility",     icon: "Award" },
  { id: "explainability",  label: "Why eligible",    icon: "BookOpen" },
  { id: "documents",       label: "Documents",       icon: "FolderOpen" },
  { id: "review",          label: "Human Review",    icon: "Users" },
  { id: "celebration",     label: "Approved",        icon: "PartyPopper" },
];

interface DemoState {
  currentStep: DemoStep;
  visitedSteps: Set<DemoStep>;
  // Profile build state — how many fields have animated in
  profileFieldsRevealed: number;
  // Eligibility reveal state
  resultsRevealed: number;
  // Documents
  documentsProcessed: number;
  documentsVerified: number;
  // Review
  reviewSubStep: number;
  // Celebration
  confettiPlayed: boolean;
  speed: number;

  // Actions
  goToStep: (step: DemoStep) => void;
  nextStep: () => void;
  prevStep: () => void;
  setProfileFieldsRevealed: (n: number) => void;
  setResultsRevealed: (n: number) => void;
  setDocumentsProcessed: (n: number) => void;
  setDocumentsVerified: (n: number) => void;
  setReviewSubStep: (n: number) => void;
  setSpeed: (s: number) => void;
  setConfettiPlayed: (b: boolean) => void;
  reset: () => void;
}

const STEP_ORDER: DemoStep[] = [
  "intro", "intake", "eligibility", "explainability",
  "documents", "review", "celebration",
];

export const useDemoStore = create<DemoState>((set, get) => ({
  currentStep: "intro",
  visitedSteps: new Set(["intro"]),
  profileFieldsRevealed: 0,
  resultsRevealed: 0,
  documentsProcessed: 0,
  documentsVerified: 0,
  reviewSubStep: 0,
  confettiPlayed: false,
  speed: 1.0,

  goToStep: (step) =>
    set((s) => {
      const next = new Set(s.visitedSteps);
      next.add(step);
      return { currentStep: step, visitedSteps: next };
    }),

  nextStep: () => {
    const { currentStep } = get();
    const idx = STEP_ORDER.indexOf(currentStep);
    if (idx < STEP_ORDER.length - 1) {
      get().goToStep(STEP_ORDER[idx + 1]);
    }
  },

  prevStep: () => {
    const { currentStep } = get();
    const idx = STEP_ORDER.indexOf(currentStep);
    if (idx > 0) {
      get().goToStep(STEP_ORDER[idx - 1]);
    }
  },

  setProfileFieldsRevealed: (n) => set({ profileFieldsRevealed: n }),
  setResultsRevealed: (n) => set({ resultsRevealed: n }),
  setDocumentsProcessed: (n) => set({ documentsProcessed: n }),
  setDocumentsVerified: (n) => set({ documentsVerified: n }),
  setReviewSubStep: (n) => set({ reviewSubStep: n }),
  setSpeed: (s) => set({ speed: s }),
  setConfettiPlayed: (b) => set({ confettiPlayed: b }),

  reset: () =>
    set({
      currentStep: "intro",
      visitedSteps: new Set(["intro"]),
      profileFieldsRevealed: 0,
      resultsRevealed: 0,
      documentsProcessed: 0,
      documentsVerified: 0,
      reviewSubStep: 0,
      confettiPlayed: false,
    }),
}));
