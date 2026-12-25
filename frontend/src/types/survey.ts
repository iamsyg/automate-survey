export type SurveyType = "household" | "individual" | "organisational" | "other";
export type SurveyStatus = "draft" | "active" | "paused" | "completed" | "archived";

export interface Survey {
  id: number;
  name: string;
  description: string | null;
  survey_type: SurveyType;
  status: SurveyStatus;
  default_language: string;
  created_at: string;
  updated_at: string;
}

export interface SurveyListResponse {
  items: Survey[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface SurveyCreate {
  name: string;
  description?: string;
  survey_type?: SurveyType;
  status?: SurveyStatus;
  default_language?: string;
}

export interface SurveyUpdate {
  name?: string;
  description?: string;
  survey_type?: SurveyType;
  status?: SurveyStatus;
  default_language?: string;
}
