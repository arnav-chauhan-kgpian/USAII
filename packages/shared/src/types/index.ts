/**
 * Sentinel — Shared TypeScript Types
 * Consumed by apps/web and any future TypeScript services.
 */

// ---------------------------------------------------------------------------
// Enums
// ---------------------------------------------------------------------------

export type UserRole = "citizen" | "case_worker" | "admin" | "super_admin";

export type ConversationPhase =
  | "intake"
  | "eligibility"
  | "documents"
  | "filing"
  | "review"
  | "completed";

export type ConversationStatus = "active" | "completed" | "escalated" | "archived";

export type MessageRole = "user" | "assistant" | "system" | "tool";

export type MessageIntent =
  | "intake"
  | "eligibility_check"
  | "doc_request"
  | "filing"
  | "escalation"
  | "general"
  | "clarification";

export type ApplicationStatus =
  | "draft"
  | "incomplete"
  | "ready_to_submit"
  | "submitted"
  | "under_review"
  | "approved"
  | "rejected"
  | "withdrawn"
  | "appealed";

export type DocumentType =
  | "government_id"
  | "passport"
  | "drivers_license"
  | "birth_certificate"
  | "social_security_card"
  | "proof_of_income"
  | "pay_stub"
  | "tax_return"
  | "bank_statement"
  | "utility_bill"
  | "lease_agreement"
  | "mortgage_statement"
  | "proof_of_disability"
  | "medical_records"
  | "proof_of_pregnancy"
  | "immigration_documents"
  | "veteran_discharge_papers"
  | "other";

export type DocumentStatus =
  | "uploaded"
  | "processing"
  | "verified"
  | "rejected"
  | "needs_review"
  | "expired";

export type ReviewType =
  | "eligibility"
  | "document_verification"
  | "application"
  | "appeal"
  | "fraud_check";

export type ReviewPriority = "low" | "medium" | "high" | "urgent";
export type ReviewStatus = "pending" | "in_progress" | "completed" | "cancelled" | "reassigned";
export type ReviewDecision = "approved" | "rejected" | "modified" | "returned_to_citizen" | "escalated_further";

export type BenefitLevel = "federal" | "state" | "local";

export type SLAStatus = "ok" | "warning" | "critical" | "breached";

// ---------------------------------------------------------------------------
// Core Entities
// ---------------------------------------------------------------------------

export interface User {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface CitizenProfile {
  id: string;
  user_id: string;
  first_name: string | null;
  last_name: string | null;
  date_of_birth: string | null;
  household_size: number | null;
  annual_income: number | null;
  income_type: string | null;
  is_veteran: boolean;
  is_disabled: boolean;
  has_children: boolean;
  number_of_children: number;
  is_pregnant: boolean;
  citizenship_status: string | null;
  housing_status: string | null;
  state_of_residence: string | null;
  zip_code: string | null;
  profile_completeness_pct: number;
  intake_completed: boolean;
  additional_info: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  citizen_id: string;
  status: ConversationStatus;
  current_phase: ConversationPhase;
  message_count: number;
  title: string | null;
  summary: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  intent: MessageIntent | null;
  confidence_score: number | null;
  requires_review: boolean;
  tool_calls: unknown[] | null;
  sequence_number: number;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Benefit {
  id: string;
  program_code: string;
  program_name: string;
  agency: string;
  level: BenefitLevel;
  state_code: string | null;
  description: string;
  eligibility_summary: string;
  required_documents: DocumentType[];
  application_url: string | null;
  is_active: boolean;
}

export interface EligibilityRule {
  rule_code: string;
  description: string;
  passed: boolean;
  actual_value: string;
  threshold: string;
  is_hard_requirement: boolean;
}

export interface EligibilityResult {
  benefit_id: string;
  program_code: string;
  program_name: string;
  eligible: boolean;
  confidence: number;
  reasoning: string;
  rules_applied: EligibilityRule[];
  missing_info: string[];
  required_documents: DocumentType[];
  estimated_benefit: string | null;
}

export interface Application {
  id: string;
  citizen_id: string;
  benefit_id: string;
  status: ApplicationStatus;
  draft_data: {
    form_fields: Record<string, unknown>;
    field_confidence: Record<string, number>;
  };
  missing_fields: Array<{
    field: string;
    reason: string;
    blocking: boolean;
  }>;
  ai_confidence_score: number | null;
  ai_reasoning: string | null;
  external_reference_id: string | null;
  submitted_at: string | null;
  decided_at: string | null;
  decision: "approved" | "rejected" | "pending" | null;
  decision_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  citizen_id: string;
  application_id: string | null;
  document_type: DocumentType;
  original_filename: string;
  storage_url: string;
  file_size_bytes: number;
  mime_type: string;
  status: DocumentStatus;
  extracted_fields: Record<string, unknown>;
  validation_flags: string[];
  extraction_confidence: number | null;
  expiry_date: string | null;
  is_expired: boolean;
  created_at: string;
  updated_at: string;
}

export interface HumanReview {
  id: string;
  application_id: string | null;
  document_id: string | null;
  citizen_id: string;
  assigned_to: string | null;
  review_type: ReviewType;
  priority: ReviewPriority;
  status: ReviewStatus;
  escalation_reason: string;
  ai_confidence_at_escalation: number | null;
  ai_context: Record<string, unknown>;
  decision: ReviewDecision | null;
  reviewer_notes: string | null;
  sla_deadline: string;
  hours_remaining: number;
  sla_status: SLAStatus;
  created_at: string;
  completed_at: string | null;
}

// ---------------------------------------------------------------------------
// API Request/Response Wrappers
// ---------------------------------------------------------------------------

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

export interface APIError {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance: string;
  errors?: Array<{ field: string; message: string; code: string }>;
  request_id: string;
}

// ---------------------------------------------------------------------------
// AI Streaming
// ---------------------------------------------------------------------------

export type StreamEventType = "token" | "complete" | "error" | "tool_call";

export interface StreamTokenEvent {
  type: "token";
  content: string;
}

export interface StreamCompleteEvent {
  type: "complete";
  message: Message;
  state_delta: {
    profile_updates?: Partial<CitizenProfile>;
    current_phase?: ConversationPhase;
    eligibility_results?: EligibilityResult[];
  };
  escalation: {
    required: boolean;
    review_id?: string;
    reason?: string;
  } | null;
}

export type StreamEvent = StreamTokenEvent | StreamCompleteEvent;
