export type CallType = "survey" | "follow_up";
export type CallStatus = "scheduled" | "initiated" | "ringing" | "in_progress" | "completed" | "failed" | "cancelled";

export interface CallSession {
  id: number;
  survey_id: number;
  respondent_id: number | null;
  respondent_group_id: number | null;
  call_type: CallType;
  scheduled_at: string;
  status: CallStatus;
  provider: string;
  provider_call_id: string | null;
  started_at: string | null;
  completed_at: string | null;
  duration_seconds: number | null;
  failure_reason: string | null;
  created_at: string;
}

export interface CallCreate {
  survey_id: number;
  respondent_id?: number;
  respondent_group_id?: number;
  call_type: CallType;
  scheduled_at: string;
}
