import api from "./api";
import type { BrowserSessionInvitation, CallCreate, CallSession } from "../types/call";

export const callService = {
  list(filters: { survey_id?: number; respondent_id?: number; respondent_group_id?: number } = {}): Promise<CallSession[]> {
    return api.get<CallSession[]>("/api/calls", { params: filters }).then((r) => r.data);
  },
  get(id: number): Promise<CallSession> {
    return api.get<CallSession>(`/api/calls/${id}`).then((r) => r.data);
  },
  create(data: CallCreate): Promise<CallSession> {
    return api.post<CallSession>("/api/calls", data).then((r) => r.data);
  },
  cancel(id: number): Promise<CallSession> {
    return api.post<CallSession>(`/api/calls/${id}/cancel`).then((r) => r.data);
  },
  invitation(token: string): Promise<BrowserSessionInvitation> {
    return api.get<BrowserSessionInvitation>(`/api/browser-sessions/${token}`).then((r) => r.data);
  },
  accept(token: string): Promise<{ session_id: number }> {
    return api.post(`/api/browser-sessions/${token}/accept`).then((r) => r.data);
  },
  decline(token: string): Promise<void> {
    return api.post(`/api/browser-sessions/${token}/decline`).then(() => undefined);
  },
  transcript(id: number): Promise<Array<{ id: number; role: string; content: string; created_at: string }>> {
    return api.get(`/api/calls/${id}/transcript`).then((r) => r.data);
  },
};
