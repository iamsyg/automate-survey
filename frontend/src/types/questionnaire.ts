export type QuestionResponseType = "text" | "integer" | "boolean" | "choice";
export type QuestionApplicableTo = "survey" | "respondent";

export interface QuestionnaireQuestion {
  id: number;
  questionnaire_id: number;
  question_key: string;
  question_text: string;
  response_type: QuestionResponseType;
  applicable_to: QuestionApplicableTo;
  required: boolean;
  validation_rules: Record<string, unknown>;
  display_order: number;
}

export interface Questionnaire {
  id: number;
  survey_id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  questions: QuestionnaireQuestion[];
}
