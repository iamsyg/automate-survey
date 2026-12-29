import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { callService } from "../services/callService";
import { voiceService } from "../services/voiceService";
import type { BrowserSessionInvitation } from "../types/call";
import type { VoiceSession } from "../types/voice";
import VoiceTest from "./VoiceTest";

export default function RespondentSession() {
  const { token = "" } = useParams<{ token: string }>();
  const [invitation, setInvitation] = useState<BrowserSessionInvitation | null>(null);
  const [voiceSession, setVoiceSession] = useState<VoiceSession | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [notificationsEnabled, setNotificationsEnabled] = useState(
    typeof Notification !== "undefined" && Notification.permission === "granted",
  );
  const lastNotifiedStatus = useRef<string | null>(null);
  const loadingSession = useRef(false);
  const voiceSessionLoaded = useRef(false);

  useEffect(() => {
    let mounted = true;
    async function refresh() {
      if (voiceSessionLoaded.current) return;
      try {
        const next = await callService.invitation(token);
        if (!mounted || voiceSessionLoaded.current) return;
        setInvitation((current) => {
          if (
            current &&
            current.id === next.id &&
            current.survey_name === next.survey_name &&
            current.respondent_label === next.respondent_label &&
            current.scheduled_at === next.scheduled_at &&
            current.status === next.status &&
            current.voice_session_id === next.voice_session_id
          ) return current;
          return next;
        });
        if (next.status === "available" && notificationsEnabled && lastNotifiedStatus.current !== "available") {
          new Notification("Your survey session is ready", { body: `${next.survey_name} is ready to start.` });
          lastNotifiedStatus.current = "available";
        }
        if ((next.status === "accepted" || next.status === "in_progress") && next.voice_session_id && !loadingSession.current) {
          loadingSession.current = true;
          try {
            const session = await voiceService.getSession(next.voice_session_id, token);
            if (mounted && !voiceSessionLoaded.current) {
              voiceSessionLoaded.current = true;
              setVoiceSession(session);
            }
          } catch {
            if (mounted) setError("Could not open this browser session.");
          } finally {
            loadingSession.current = false;
          }
        }
      } catch {
        if (mounted) setError("This invitation link is invalid or no longer available.");
      }
    }
    refresh();
    const interval = window.setInterval(refresh, 3000);
    return () => { mounted = false; window.clearInterval(interval); };
  }, [token, notificationsEnabled]);

  async function enableNotifications() {
    if (typeof Notification === "undefined") return;
    const permission = await Notification.requestPermission();
    setNotificationsEnabled(permission === "granted");
  }

  async function accept() {
    setBusy(true);
    setError(null);
    loadingSession.current = true;
    try {
      const result = await callService.accept(token);
      const session = await voiceService.getSession(result.session_id, token);
      voiceSessionLoaded.current = true;
      setVoiceSession(session);
    } catch (err: unknown) {
      const message = (err as { response?: { data?: { error?: string; detail?: string } } })?.response?.data;
      setError(message?.error ?? message?.detail ?? "Could not accept this browser session.");
    } finally {
      loadingSession.current = false;
      setBusy(false);
    }
  }

  async function decline() {
    setBusy(true);
    setError(null);
    try {
      await callService.decline(token);
      setInvitation((current) => current ? { ...current, status: "declined" } : current);
    } catch {
      setError("Could not decline this browser session.");
    } finally {
      setBusy(false);
    }
  }

  if (voiceSession) return <VoiceTest initialSession={voiceSession} inviteToken={token} />;

  return <main className="mx-auto mt-12 max-w-xl rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
    <h1 className="text-xl font-semibold">Survey browser session</h1>
    {error && <p role="alert" className="mt-4 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
    {invitation && <div className="mt-4 space-y-2 text-sm text-gray-600">
      <p><span className="font-medium text-gray-800">Survey:</span> {invitation.survey_name}</p>
      <p><span className="font-medium text-gray-800">For:</span> {invitation.respondent_label}</p>
      <p><span className="font-medium text-gray-800">Scheduled:</span> {new Date(invitation.scheduled_at).toLocaleString()}</p>
    </div>}
    {invitation?.status === "scheduled" && <p className="mt-5 rounded bg-blue-50 p-3 text-sm text-blue-900">Your session is scheduled. Keep this page open; it will notify you when the survey is ready.</p>}
    {invitation?.status === "available" && <div role="alert" className="mt-5 rounded border border-green-200 bg-green-50 p-4">
      <h2 className="font-semibold text-green-900">Your survey session is ready</h2>
      <p className="mt-1 text-sm text-green-800">You can accept and start now, or decline the session.</p>
      <div className="mt-4 flex gap-3">
        <button type="button" disabled={busy} onClick={accept} className="rounded bg-green-700 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">{busy ? "Opening…" : "Accept session"}</button>
        <button type="button" disabled={busy} onClick={decline} className="rounded border border-gray-300 px-4 py-2 text-sm disabled:opacity-50">Decline</button>
      </div>
    </div>}
    {invitation?.status === "accepted" && <p className="mt-5 rounded bg-blue-50 p-3 text-sm text-blue-900">Opening your voice session…</p>}
    {invitation?.status === "in_progress" && <p className="mt-5 rounded bg-blue-50 p-3 text-sm text-blue-900">This session is already in progress. Reconnecting…</p>}
    {invitation?.status === "declined" && <p className="mt-5 rounded bg-gray-100 p-3 text-sm text-gray-700">You declined this session.</p>}
    {invitation?.status === "completed" && <p className="mt-5 rounded bg-gray-100 p-3 text-sm text-gray-700">This survey session is complete.</p>}
    {invitation?.status === "cancelled" && <p className="mt-5 rounded bg-gray-100 p-3 text-sm text-gray-700">This session was cancelled by the survey operator.</p>}
    {invitation?.status === "stopped" && <p className="mt-5 rounded bg-gray-100 p-3 text-sm text-gray-700">This session was stopped before completion.</p>}
    {invitation?.status === "failed" && <p className="mt-5 rounded bg-red-50 p-3 text-sm text-red-800">This browser session could not be completed. Contact the survey operator.</p>}
    {typeof Notification !== "undefined" && invitation?.status === "scheduled" && !notificationsEnabled && <button type="button" onClick={enableNotifications} className="mt-4 text-sm text-blue-700 underline">Enable browser notifications</button>}
    <p className="mt-6 text-xs text-gray-500">Your microphone is used only after you accept. You can stop the session at any time.</p>
  </main>;
}
