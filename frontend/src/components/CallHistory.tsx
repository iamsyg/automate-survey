import { useCallback, useEffect, useState } from "react";
import { callService } from "../services/callService";
import type { CallSession } from "../types/call";

type Filters = { survey_id?: number; respondent_id?: number; respondent_group_id?: number };

export default function CallHistory({ filters, compact = false }: { filters: Filters; compact?: boolean }) {
  const [calls, setCalls] = useState<CallSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => {
    setLoading(true);
    callService.list(filters).then(setCalls).catch(() => setError("Could not load call history.")).finally(() => setLoading(false));
  }, [filters.survey_id, filters.respondent_id, filters.respondent_group_id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    const interval = window.setInterval(load, 5000);
    return () => window.clearInterval(interval);
  }, [load]);

  async function cancel(id: number) {
    try { await callService.cancel(id); load(); }
    catch { setError("This call could not be cancelled. It may already have started."); }
  }

  if (loading) return <p className="text-sm text-gray-400">Loading call history…</p>;
  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>;
  if (!calls.length) return <p className="text-sm text-gray-400">No calls scheduled yet.</p>;
  return <div className={compact ? "space-y-2" : "overflow-hidden rounded-lg border border-gray-200 bg-white"}>
    {calls.map((call) => <div key={call.id} className={compact ? "flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 py-2 last:border-0" : "flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 px-4 py-3 last:border-0"}>
      <div className="min-w-0">
        <p className="text-sm font-medium capitalize">{call.call_type.replace("_", " ")} call · {call.respondent_id ? `Respondent #${call.respondent_id}` : `Group #${call.respondent_group_id}`}</p>
        <p className="text-xs text-gray-500">{new Date(call.scheduled_at).toLocaleString()} · {call.provider}</p>
        {call.failure_reason && <p className="text-xs text-red-600">{call.failure_reason}</p>}
      </div>
      <div className="flex items-center gap-3">
        <span className={`rounded-full px-2.5 py-1 text-xs capitalize ${call.status === "completed" ? "bg-green-50 text-green-700" : call.status === "failed" ? "bg-red-50 text-red-700" : call.status === "cancelled" ? "bg-gray-100 text-gray-500" : "bg-blue-50 text-blue-700"}`}>{call.status.replace("_", " ")}</span>
        {call.status === "scheduled" && <button onClick={() => cancel(call.id)} className="text-xs text-red-600 hover:text-red-800">Cancel</button>}
      </div>
    </div>)}
  </div>;
}
