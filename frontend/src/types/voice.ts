export type ConversationState =
  | "INITIAL_GREETING"
  | "LANGUAGE_SELECTION"
  | "PURPOSE_AND_CONSENT"
  | "QUESTIONNAIRE"
  | "ANSWER_CAPTURE"
  | "ANSWER_CONFIRMATION"
  | "COMPLETED";

export type VoiceSessionStatus = "active" | "completed" | "error" | "abandoned";
export type MessageRole = "agent" | "respondent" | "system";

export interface VoiceMessage {
  id: number;
  role: MessageRole;
  content: string;
  english_text?: string | null;
  question_key: string | null;
  created_at: string;
}

export interface VoiceSession {
  id: number;
  survey_id: number;
  questionnaire_id: number;
  call_session_id: number | null;
  language: string;
  state: ConversationState;
  current_question_index: number;
  status: VoiceSessionStatus;
  created_at: string;
  messages: VoiceMessage[];
}

export interface TurnResult {
  state: ConversationState;
  agent_text: string;
  agent_audio_b64: string | null;
  transcript: string | null;
  completed: boolean;
  error: string | null;
  retryable?: boolean;
  language?: string | null;
}

export interface VoiceLanguage {
  code: string;
  name: string;
  native_name: string;
}
