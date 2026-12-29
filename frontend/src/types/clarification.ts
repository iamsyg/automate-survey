export type ClarificationStatus = "pending" | "scheduled" | "completed" | "resolved" | "cancelled";

export interface Clarification {
  id: number;
  survey_id: number;
  reconciliation_id: number;
  respondent_id: number;
  question_id: number;
  source_response_id: number | null;
  answer_response_id: number | null;
  call_session_id: number | null;
  prompt: string;
  status: ClarificationStatus;
  resolution_note: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  scheduled_at: string | null;
  invite_token: string | null;
}

export interface ClarificationList {
  items: Clarification[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
