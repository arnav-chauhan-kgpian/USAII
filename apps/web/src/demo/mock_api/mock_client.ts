/**
 * Deterministic mock API client.
 *
 * No network calls — all responses are seeded data.
 * No randomness — replays the same demo every time.
 * Built-in latencies are configurable globally so the demo can be sped up.
 */

import {
  SARAH_PROFILE,
  ELIGIBILITY_RESULTS,
  CONVERSATION,
  DEMO_DOCUMENTS,
  DEMO_REVIEWER,
  DEMO_CASE,
  REVIEWER_ACTION,
  DEMO_AUDIT_TRAIL,
} from "../seed";

// ─── Global speed knob — adjust to make the demo faster/slower ──────────────

export let DEMO_SPEED_MULTIPLIER = 1.0;
export const setDemoSpeed = (multiplier: number) => {
  DEMO_SPEED_MULTIPLIER = Math.max(0.1, Math.min(5, multiplier));
};
export const scaledDelay = (ms: number) => Math.round(ms / DEMO_SPEED_MULTIPLIER);

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, scaledDelay(ms)));

// ─── Mock client ────────────────────────────────────────────────────────────

export const mockApi = {
  // Profile
  async getProfile() {
    await sleep(120);
    return SARAH_PROFILE;
  },

  // Conversation
  async getConversation() {
    await sleep(80);
    return CONVERSATION;
  },

  // Eligibility
  async getEligibilityResults() {
    await sleep(180);
    return ELIGIBILITY_RESULTS;
  },

  async getEligibilityForProgram(programCode: string) {
    await sleep(120);
    return ELIGIBILITY_RESULTS.find((r) => r.programCode === programCode) ?? null;
  },

  // Documents
  async getDocuments() {
    await sleep(100);
    return DEMO_DOCUMENTS;
  },

  // Mocked OCR — returns one document with realistic timing
  async processDocument(documentType: string, onProgress?: (pct: number) => void) {
    const doc = DEMO_DOCUMENTS.find((d) => d.documentType === documentType);
    if (!doc) throw new Error(`No mocked document for type ${documentType}`);
    // Simulate streaming progress
    for (let i = 1; i <= 10; i++) {
      await sleep(120);
      onProgress?.(i * 10);
    }
    return doc;
  },

  // Review
  async getReviewer() {
    await sleep(80);
    return DEMO_REVIEWER;
  },

  async getReviewCase() {
    await sleep(120);
    return DEMO_CASE;
  },

  async approveCase() {
    await sleep(200);
    return REVIEWER_ACTION;
  },

  // Audit
  async getAuditTrail() {
    await sleep(100);
    return DEMO_AUDIT_TRAIL;
  },
};

// ─── Streaming text helper ──────────────────────────────────────────────────

export async function* streamText(
  text: string,
  charsPerStep: number = 3,
  stepMs: number = 18,
): AsyncGenerator<string> {
  for (let i = 0; i <= text.length; i += charsPerStep) {
    await sleep(stepMs);
    yield text.slice(0, Math.min(i, text.length));
  }
}
