import { useCallback, useEffect, useState } from "react";
import { callService } from "../services/callService";
import type { CallSession } from "../types/call";

type Filters = { survey_id?: number; respondent_id?: number; respondent_group_id?: number };

export default function CallHistory({ filters, compact = false }: { filters: Filters; compact?: boolean }) {
  const [calls, setCalls] = useState<CallSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [transcripts, setTranscripts] = useState<Record<number, Array<{ id: number; role: string; content: string; created_at: string }>>>({});
  const [transcriptErrors, setTranscriptErrors] = useState<Record<number, string>>({});
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const load = useCallback((showLoading = true) => {
    if (showLoading) setLoading(true);
    callService.list(filters).then(setCalls).catch(() => setError("Could not load call history.")).finally(() => setLoading(false));
  }, [filters.survey_id, filters.respondent_id, filters.respondent_group_id]);
  useEffect(() => { load(); }, [load]);

  async function cancel(id: number) {
    if (!window.confirm("Cancel this scheduled browser session?")) return;
    try { await callService.cancel(id); load(false); }
    catch { setError("This call could not be cancelled. It may already have started."); }
  }

  async function loadTranscript(id: number) {
    if (transcripts[id]) {
      setTranscripts((current) => { const next = { ...current }; delete next[id]; return next; });
      return;
    }
    try {
      const items = await callService.transcript(id);
      setTranscripts((current) => ({ ...current, [id]: items }));
      setTranscriptErrors((current) => { const next = { ...current }; delete next[id]; return next; });
    } catch {
      setTranscriptErrors((current) => ({ ...current, [id]: "Could not load transcript." }));
    }
  }

  async function copyInvite(call: CallSession) {
    const link = `${window.location.origin}/respond/${call.invite_token}`;
    try {
      await navigator.clipboard.writeText(link);
      setCopiedId(call.id);
      window.setTimeout(() => setCopiedId((current) => current === call.id ? null : current), 1800);
    } catch {
      window.prompt("Copy this respondent session link:", link);
    }
  }

  if (loading) return <p className="text-sm text-gray-400">Loading call history…</p>;
  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>;
  if (!calls.length) return <div className="flex items-center justify-between gap-3">
    <p className="text-sm text-gray-400">No calls scheduled yet.</p>
    <button type="button" onClick={() => load()} className="text-xs text-blue-600 hover:text-blue-800">Refresh</button>
  </div>;
  return <div className={compact ? "space-y-2" : "overflow-hidden rounded-lg border border-gray-200 bg-white"}>
    <div className="flex justify-end px-3 py-2">
      <button type="button" onClick={() => load()} className="text-xs text-blue-600 hover:text-blue-800">Refresh</button>
    </div>
    {calls.map((call) => <div key={call.id} className={compact ? "flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 py-2 last:border-0" : "flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 px-4 py-3 last:border-0"}>
      <div className="min-w-0">
        <p className="text-sm font-medium capitalize">{call.call_type.replace("_", " ")} call · {call.respondent_id ? `Respondent #${call.respondent_id}` : `Group #${call.respondent_group_id}`}</p>
        <p className="text-xs text-gray-500">Scheduled {new Date(call.scheduled_at).toLocaleString()}</p>
        {(call.status === "scheduled" || call.status === "available") && <button onClick={() => copyInvite(call)} className="mt-1 text-xs text-blue-600 hover:text-blue-800">{copiedId === call.id ? "Invite link copied" : "Copy respondent invite link"}</button>}
        {call.failure_reason && <p className="text-xs text-red-600">{call.failure_reason}</p>}
        {call.duration_seconds !== null && <p className="text-xs text-gray-500">Duration: {Math.floor(call.duration_seconds / 60)}m {call.duration_seconds % 60}s</p>}
        {transcriptErrors[call.id] && <p role="alert" className="text-xs text-red-600">{transcriptErrors[call.id]}</p>}
        {transcripts[call.id] && <div className="mt-2 max-h-40 overflow-y-auto rounded bg-gray-50 p-2 text-xs space-y-1">
          {transcripts[call.id].length ? transcripts[call.id].map((message) => <p key={message.id}><strong className="capitalize">{message.role}:</strong> {message.content}</p>) : <p className="text-gray-500">No transcript available.</p>}
        </div>}
      </div>
      <div className="flex items-center gap-3">
        <span className={`rounded-full px-2.5 py-1 text-xs capitalize ${call.status === "completed" ? "bg-green-50 text-green-700" : call.status === "failed" ? "bg-red-50 text-red-700" : call.status === "cancelled" ? "bg-gray-100 text-gray-500" : "bg-blue-50 text-blue-700"}`}>{call.status.replace("_", " ")}</span>
        {(call.status === "scheduled" || call.status === "available") && <button onClick={() => cancel(call.id)} className="text-xs text-red-600 hover:text-red-800">Cancel</button>}
        {(call.status === "completed" || call.status === "failed" || call.status === "in_progress") && <button onClick={() => loadTranscript(call.id)} className="text-xs text-blue-600 hover:text-blue-800">{transcripts[call.id] ? "Hide transcript" : "Transcript"}</button>}
      </div>
    </div>)}
  </div>;
}
