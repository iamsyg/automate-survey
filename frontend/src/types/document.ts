export type DocumentStatus = "queued" | "parsing" | "extracting" | "review" | "approved" | "failed";
export type ContentType = "printed" | "handwritten" | "mixed";

export interface SurveyDocument {
  id: number;
  survey_id: number;
  filename: string;
  media_type: string;
  size_bytes: number;
  language: string;
  content_type: ContentType;
  status: DocumentStatus;
  error: string | null;
  created_at: string;
  approved_at: string | null;
}

export interface DocumentDetail extends SurveyDocument {
  parse_result: Record<string, unknown> | null;
  extraction: Record<string, unknown> | null;
  reviewed_data: Record<string, unknown> | null;
}

export interface DocumentLanguage {
  code: string;
  name: string;
}
