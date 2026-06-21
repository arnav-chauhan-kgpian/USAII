"use client";
import React from "react";
import { DemoFrame, useDemoStore, scenarios } from "@/demo";

export default function DemoPage() {
  const currentStep = useDemoStore((s) => s.currentStep);

  return (
    <DemoFrame>
      {currentStep === "intro"          && <scenarios.IntroScene />}
      {currentStep === "intake"         && <scenarios.IntakeScene />}
      {currentStep === "eligibility"    && <scenarios.EligibilityScene />}
      {currentStep === "explainability" && <scenarios.ExplainabilityScene />}
      {currentStep === "documents"      && <scenarios.DocumentsScene />}
      {currentStep === "review"         && <scenarios.ReviewScene />}
      {currentStep === "celebration"    && <scenarios.CelebrationScene />}
    </DemoFrame>
  );
}
