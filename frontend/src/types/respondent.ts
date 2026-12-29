export type RespondentStatus = "active" | "inactive" | "opted_out";

export interface Respondent {
  id: number;
  survey_id: number;
  full_name: string;
  phone_number: string | null;
  email: string | null;
  preferred_language: string;
  status: RespondentStatus;
  created_at: string;
  updated_at: string;
}

export interface RespondentCreate {
  full_name: string;
  phone_number?: string | null;
  email?: string;
  preferred_language?: string;
  status?: RespondentStatus;
}

export interface RespondentUpdate {
  full_name?: string;
  phone_number?: string | null;
  email?: string;
  preferred_language?: string;
  status?: RespondentStatus;
}

export interface GroupMember {
  respondent_id: number;
  is_primary: boolean;
  respondent: Respondent;
}

export interface RespondentGroup {
  id: number;
  survey_id: number;
  group_name: string;
  description: string | null;
  created_at: string;
  members: GroupMember[];
}

export interface GroupCreate {
  group_name: string;
  description?: string;
}

export interface AddMemberRequest {
  respondent_id: number;
  is_primary?: boolean;
}
