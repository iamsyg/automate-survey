import type { ReconciliationResult } from "./reconciliation";
import type { SurveyResponse } from "./response";
import type { SurveyStatus } from "./survey";

export type ReviewStatus = "pending" | "reviewed" | "needs_verification";

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ReviewDecision {
  status: ReviewStatus;
  note: string | null;
  reviewer: string | null;
  decided_at: string | null;
  reviewed_at: string | null;
}

export interface ReviewSummary extends ReviewDecision {
  survey_id: number;
  survey_name: string;
  survey_status: SurveyStatus;
  respondent_count: number;
  record_count: number;
  completed_records: number;
  response_count: number;
  pending_records: number;
  reviewed_records: number;
  verification_records: number;
  discrepancy_count: number;
  unresolved_clarifications: number;
}

export interface ReviewAudit {
  id: number;
  survey_id: number;
  call_session_id: number | null;
  previous_status: ReviewStatus;
  status: ReviewStatus;
  note: string | null;
  reviewer: string | null;
  created_at: string;
}

export interface ReviewResponse extends Omit<SurveyResponse, "respondent_id" | "respondent_name"> {
  respondent_id: number | null;
  respondent_name: string | null;
  corrections: Array<{
    id: number;
    previous_value: { value: string | number | boolean | null } | null;
    corrected_value: { value: string | number | boolean | null };
    note: string | null;
    created_at: string;
  }>;
}

export interface ReviewRecord extends ReviewDecision {
  call_session_id: number;
  respondent_id: number | null;
  respondent_name: string;
  call_type: string;
  call_status: string;
  scheduled_at: string;
  responses: ReviewResponse[];
  transcript: Array<{ id: number; role: string; content: string; english_text?: string | null; created_at: string }>;
}

export interface ReviewClarification {
  id: number;
  respondent_id: number;
  respondent_name: string;
  reconciliation_id: number;
  source_response_id: number | null;
  answer_response_id: number | null;
  call_session_id: number | null;
  prompt: string;
  status: string;
  resolution_note: string | null;
  created_at: string;
}

export interface ReviewDetail {
  summary: ReviewSummary;
  records: Page<ReviewRecord>;
  discrepancies: ReconciliationResult[];
  clarifications: ReviewClarification[];
  audit: Page<ReviewAudit>;
}

export interface ReviewUpdate {
  status: ReviewStatus;
  note?: string;
  reviewer?: string;
  call_session_id?: number;
}
