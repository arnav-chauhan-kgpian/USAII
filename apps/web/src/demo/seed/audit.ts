/**
 * Demo audit trail for Sarah's full journey — for the "transparency" beat.
 */

export interface DemoAuditEvent {
  id: string;
  eventType: string;
  actorRole: "ai_agent" | "system" | "reviewer" | "citizen";
  actorName: string;
  description: string;
  timeAgo: string;
  confidence?: number;
  integrityOk: boolean;
}

export const DEMO_AUDIT_TRAIL: DemoAuditEvent[] = [
  {
    id: "audit_1",
    eventType: "intake.profile_built",
    actorRole: "ai_agent",
    actorName: "Intake Agent",
    description: "Citizen profile built from natural-language conversation",
    timeAgo: "5 minutes ago",
    confidence: 0.94,
    integrityOk: true,
  },
  {
    id: "audit_2",
    eventType: "eligibility.evaluated",
    actorRole: "ai_agent",
    actorName: "Eligibility Engine",
    description: "Evaluated 28 rules across 4 programs",
    timeAgo: "4 minutes ago",
    confidence: 0.89,
    integrityOk: true,
  },
  {
    id: "audit_3",
    eventType: "document.verified",
    actorRole: "ai_agent",
    actorName: "Document OCR",
    description: "Driver's license verified (97% confidence)",
    timeAgo: "3 minutes ago",
    confidence: 0.97,
    integrityOk: true,
  },
  {
    id: "audit_4",
    eventType: "document.verified",
    actorRole: "ai_agent",
    actorName: "Document OCR",
    description: "Pay stub verified — income confirmed",
    timeAgo: "3 minutes ago",
    confidence: 0.94,
    integrityOk: true,
  },
  {
    id: "audit_5",
    eventType: "case.escalated",
    actorRole: "system",
    actorName: "Escalation Engine",
    description: "Section 8 case escalated (confidence 0.68, borderline income)",
    timeAgo: "2 minutes ago",
    confidence: 0.68,
    integrityOk: true,
  },
  {
    id: "audit_6",
    eventType: "case.assigned",
    actorRole: "system",
    actorName: "Assignment Engine",
    description: "Assigned to Maria Santos (Housing Specialist, Senior)",
    timeAgo: "2 minutes ago",
    integrityOk: true,
  },
  {
    id: "audit_7",
    eventType: "decision.approved",
    actorRole: "reviewer",
    actorName: "Maria Santos",
    description: "Approved Section 8 — added to standard voucher queue",
    timeAgo: "1 minute ago",
    confidence: 0.68,
    integrityOk: true,
  },
];
