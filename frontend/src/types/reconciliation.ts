export type ReconciliationStatus =
  | "consistent"
  | "needs_clarification"
  | "incomplete"
  | "human_review";

export interface ComparedValue {
  respondent_id: number;
  respondent_name: string;
  response_id: number | null;
  value: string | number | boolean | null;
}

export interface ReconciliationResult {
  id: number;
  survey_id: number;
  respondent_group_id: number | null;
  respondent_group_name: string | null;
  question_id: number;
  question_key: string;
  question_text: string;
  status: ReconciliationStatus;
  explanation: string;
  compared_values: ComparedValue[];
  created_at: string;
  updated_at: string;
}

export interface ReconciliationListResult {
  items: ReconciliationResult[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
