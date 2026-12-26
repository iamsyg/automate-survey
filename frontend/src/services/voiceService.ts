import api from "./api";
import type { VoiceSession, TurnResult } from "../types/voice";

const WS_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000")
  .replace(/^http/, "ws");

export const voiceService = {
  createSession(surveyId: number): Promise<VoiceSession> {
    return api
      .post<VoiceSession>("/api/voice/sessions", { survey_id: surveyId })
      .then((r) => r.data);
  },

  getSession(sessionId: number): Promise<VoiceSession> {
    return api
      .get<VoiceSession>(`/api/voice/sessions/${sessionId}`)
      .then((r) => r.data);
  },

  stopSession(sessionId: number): Promise<VoiceSession> {
    return api
      .post<VoiceSession>(`/api/voice/sessions/${sessionId}/stop`)
      .then((r) => r.data);
  },

  textTurn(sessionId: number, text: string): Promise<TurnResult> {
    return api
      .post<TurnResult>(`/api/voice/sessions/${sessionId}/text`, { text })
      .then((r) => r.data);
  },

  openWebSocket(sessionId: number): WebSocket {
    return new WebSocket(`${WS_BASE}/api/voice/sessions/${sessionId}/ws`);
  },
};
