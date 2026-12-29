import api from "./api";
import type { VoiceSession, TurnResult, VoiceLanguage } from "../types/voice";

const WS_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000")
  .replace(/^http/, "ws");

export const voiceService = {
  listLanguages(): Promise<VoiceLanguage[]> {
    return api.get<VoiceLanguage[]>("/api/voice/languages").then((r) => r.data);
  },

  createSession(surveyId: number): Promise<VoiceSession> {
    return api
      .post<VoiceSession>("/api/voice/sessions", { survey_id: surveyId })
      .then((r) => r.data);
  },

  getSession(sessionId: number, inviteToken?: string): Promise<VoiceSession> {
    return api
      .get<VoiceSession>(`/api/voice/sessions/${sessionId}`, { params: inviteToken ? { invite_token: inviteToken } : undefined })
      .then((r) => r.data);
  },

  stopSession(sessionId: number, inviteToken?: string): Promise<VoiceSession> {
    return api
      .post<VoiceSession>(`/api/voice/sessions/${sessionId}/stop`, null, { params: inviteToken ? { invite_token: inviteToken } : undefined })
      .then((r) => r.data);
  },

  textTurn(sessionId: number, text: string, inviteToken?: string): Promise<TurnResult> {
    return api
      .post<TurnResult>(`/api/voice/sessions/${sessionId}/text`, { text, invite_token: inviteToken })
      .then((r) => r.data);
  },

  openWebSocket(sessionId: number, inviteToken?: string): WebSocket {
    const token = inviteToken ? `?invite_token=${encodeURIComponent(inviteToken)}` : "";
    return new WebSocket(`${WS_BASE}/api/voice/sessions/${sessionId}/ws${token}`);
  },
};
