import api from "./api";
import type { CallCreate, CallSession } from "../types/call";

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
};
