export type ResponseStatus = "unconfirmed" | "confirmed" | "corrected";
export type ResponseType = "text" | "integer" | "boolean" | "choice";

export interface ExtractedValue {
  value: string | number | boolean | null;
}

export interface SurveyResponse {
  id: number;
  survey_id: number;
  respondent_id: number;
  respondent_name: string;
  respondent_group_id: number | null;
  call_session_id: number;
  question_id: number;
  question_key: string;
  question_text: string;
  response_type: ResponseType;
  raw_transcript: string;
  extracted_value: ExtractedValue;
  confirmed_value: ExtractedValue | null;
  confidence_score: number | null;
  source: string;
  status: ResponseStatus;
  created_at: string;
  updated_at: string;
}

export interface SurveyResponseListResult {
  items: SurveyResponse[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface ResponseCorrection {
  corrected_value: ExtractedValue;
  note?: string;
}
