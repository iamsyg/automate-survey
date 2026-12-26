import type { SurveyStatus } from "./survey";

export type ReviewStatus = "pending" | "reviewed" | "needs_verification";

export interface ReviewAuditEntry {
  id: number;
  status: ReviewStatus;
  reviewer_notes: string | null;
  reviewed_at: string;
}

export interface ReviewSummary {
  survey_id: number;
  survey_name: string;
  survey_status: SurveyStatus;
  respondent_count: number;
  respondent_group_count: number;
  latest_review: ReviewAuditEntry | null;
  review_status: ReviewStatus;
  reviewer_notes: string | null;
  reviewed_at: string | null;
}

export interface ReviewDetail extends ReviewSummary {
  review_history: ReviewAuditEntry[];
}
