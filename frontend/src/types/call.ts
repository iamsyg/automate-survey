export type CallType = "survey" | "follow_up";
export type CallStatus = "scheduled" | "available" | "accepted" | "declined" | "in_progress" | "completed" | "failed" | "cancelled" | "stopped";

export interface CallSession {
  id: number;
  survey_id: number;
  respondent_id: number | null;
  respondent_group_id: number | null;
  call_type: CallType;
  scheduled_at: string;
  invite_token: string;
  status: CallStatus;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  failure_reason: string | null;
  created_at: string;
}

export interface BrowserSessionInvitation {
  id: number;
  survey_id: number;
  survey_name: string;
  respondent_label: string;
  scheduled_at: string;
  status: CallStatus;
  voice_session_id: number | null;
}

export interface CallCreate {
  survey_id: number;
  respondent_id?: number;
  respondent_group_id?: number;
  call_type: CallType;
  scheduled_at: string;
}
