import { useEffect, useState } from "react";
import { clarificationService } from "../services/clarificationService";
import type { Clarification } from "../types/clarification";
import type { ReconciliationResult } from "../types/reconciliation";

const USE_MOCK = import.meta.env.DEV && import.meta.env.VITE_USE_MOCK_RESPONSES === "true";
const buttonClass = "rounded border border-gray-300 px-3 py-1.5 text-xs font-medium hover:bg-gray-50 disabled:opacity-50";
const primaryClass = "rounded bg-blue-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-800 disabled:opacity-50";

function errorMessage(error: unknown): string {
  const data = (error as { response?: { data?: { error?: unknown; detail?: unknown } } })?.response?.data;
  if (typeof data?.error === "string") return data.error;
  if (typeof data?.detail === "string") return data.detail;
  return "Could not update clarifications. Please try again.";
}

export default function ClarificationPanel({ result }: { result: ReconciliationResult }) {
  const [items, setItems] = useState<Clarification[]>([]);
  const [loading, setLoading] = useState(!USE_MOCK);
  const [loaded, setLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [respondentId, setRespondentId] = useState<number | null>(null);
  const [action, setAction] = useState<{ id: number; kind: "schedule" | "resolve" } | null>(null);
  const [scheduledAt, setScheduledAt] = useState("");
  const [note, setNote] = useState("");

  useEffect(() => {
    if (USE_MOCK) return;
    let active = true;
    setLoading(true);
    setLoaded(false);
    setError(null);
    clarificationService.listForResult(result.survey_id, result.id)
      .then((data) => { if (active) { setItems(data); setLoaded(true); } })
      .catch((err: unknown) => { if (active) setError(errorMessage(err)); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [result.survey_id, result.id]);

  async function refresh() {
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      setItems(await clarificationService.listForResult(result.survey_id, result.id));
      setLoaded(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  const available = result.compared_values.filter((person) =>
    !items.some((item) => item.respondent_id === person.respondent_id &&
      ["pending", "scheduled", "completed"].includes(item.status)),
  );
  const selectedId = available.some((person) => person.respondent_id === respondentId)
    ? respondentId : available[0]?.respondent_id ?? null;

  async function run(operation: () => Promise<Clarification>, message: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await operation();
      setItems((previous) => [updated, ...previous.filter((item) => item.id !== updated.id)]
        .sort((a, b) => b.id - a.id));
      setAction(null);
      setScheduledAt("");
      setNote("");
      setNotice(message);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function schedule(id: number) {
    const date = new Date(scheduledAt);
    if (!scheduledAt || !Number.isFinite(date.getTime()) || date.getTime() <= Date.now()) {
      setError("Choose a future date and time.");
      return;
    }
    void run(() => clarificationService.schedule(id, date.toISOString()), "Follow-up scheduled.");
  }

  async function copyLink(token: string) {
    const link = new URL(`/respond/${encodeURIComponent(token)}`, window.location.origin).href;
    setError(null);
    try {
      await navigator.clipboard.writeText(link);
      setNotice("Invitation link copied.");
    } catch {
      setNotice("Clipboard unavailable. Select and copy the invitation link below.");
    }
  }

  return (
    <section className="space-y-3 border-t border-gray-100 pt-3">
      <div className="flex items-center justify-between gap-2">
        <h4 className="text-sm font-semibold text-gray-800">Clarifications</h4>
        {!USE_MOCK && <button type="button" className={buttonClass} disabled={busy || loading} onClick={() => void refresh()}>Refresh</button>}
      </div>
      {USE_MOCK && <p className="text-xs text-gray-500">Clarification actions require the live API. Disable mock responses to use them.</p>}
      {loading && <p className="text-xs text-gray-500">Loading clarifications…</p>}
      {error && <p role="alert" className="text-xs text-red-700">{error}</p>}
      {notice && <p role="status" className="text-xs text-green-700">{notice}</p>}
      {!USE_MOCK && !loading && !loaded && <button type="button" className={buttonClass} onClick={() => void refresh()}>Retry</button>}
      {!USE_MOCK && loaded && result.status !== "consistent" && available.length > 0 && (
        <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
          event.preventDefault();
          if (selectedId !== null) void run(() => clarificationService.create(result.id, selectedId), "Clarification created.");
        }}>
          <label className="flex flex-col gap-1 text-xs text-gray-600">
            Respondent
            <select className="rounded border border-gray-300 bg-white px-2 py-1.5 text-sm" value={selectedId ?? ""}
              disabled={busy || loading} onChange={(event) => setRespondentId(Number(event.target.value))}>
              {available.map((person) => <option key={person.respondent_id} value={person.respondent_id}>{person.respondent_name}</option>)}
            </select>
          </label>
          <button type="submit" className={primaryClass} disabled={busy || loading}>Create clarification</button>
        </form>
      )}
      {!USE_MOCK && loaded && items.length === 0 && <p className="text-xs text-gray-500">No clarification requests yet.</p>}
      {items.map((item) => {
        const name = result.compared_values.find((person) => person.respondent_id === item.respondent_id)?.respondent_name
          ?? `Respondent #${item.respondent_id}`;
        const link = item.invite_token
          ? new URL(`/respond/${encodeURIComponent(item.invite_token)}`, window.location.origin).href : null;
        return (
          <article key={item.id} className="space-y-2 rounded border border-gray-200 bg-gray-50 p-3">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="font-medium text-gray-800">{name}</span>
              <span className="rounded bg-white px-2 py-0.5 text-xs capitalize text-gray-600">{item.status}</span>
              <span className="text-xs text-gray-500">Request #{item.id}</span>
            </div>
            <p className="text-sm text-gray-700">{item.prompt}</p>
            <p className="text-xs text-gray-500">
              {item.source_response_id ? `Original response #${item.source_response_id}` : "No original response"}
              {item.answer_response_id && ` · Follow-up response #${item.answer_response_id}`}
            </p>
            {item.scheduled_at && <p className="text-xs text-gray-600">Scheduled {new Date(item.scheduled_at).toLocaleString()}</p>}
            {item.resolution_note && <p className="text-xs text-gray-600">Note: {item.resolution_note}</p>}
            {item.status === "scheduled" && link && <div className="flex flex-wrap items-center gap-2">
              <button type="button" className={buttonClass} onClick={() => void copyLink(item.invite_token!)}>Copy invitation link</button>
              <input aria-label="Follow-up invitation link" readOnly value={link} onFocus={(event) => event.target.select()}
                className="min-w-0 flex-1 rounded border border-gray-300 bg-white px-2 py-1 text-xs" />
            </div>}
            <div className="flex flex-wrap gap-2">
              {item.status === "pending" && <button type="button" className={buttonClass} disabled={busy || loading}
                onClick={() => { setAction({ id: item.id, kind: "schedule" }); setError(null); setScheduledAt(""); }}>Schedule follow-up</button>}
              {(item.status === "pending" || item.status === "completed") && <button type="button" className={buttonClass} disabled={busy || loading}
                onClick={() => { setAction({ id: item.id, kind: "resolve" }); setError(null); setNote(""); }}>Resolve with note</button>}
              {["pending", "scheduled", "completed"].includes(item.status) && <button type="button" className={buttonClass}
                disabled={busy || loading} onClick={() => {
                  if (window.confirm("Cancel this clarification request?")) void run(() => clarificationService.cancel(item.id), "Clarification cancelled.");
                }}>Cancel request</button>}
            </div>
            {action?.id === item.id && (
              <form className="space-y-2" onSubmit={(event) => {
                event.preventDefault();
                if (action.kind === "schedule") schedule(item.id);
                else if (!note.trim()) setError("Enter a resolution note.");
                else void run(() => clarificationService.resolve(item.id, note.trim()), "Clarification resolved.");
              }}>
                {action.kind === "schedule" ? <label className="block text-xs text-gray-600">
                  Follow-up date and time (local)
                  <input type="datetime-local" required value={scheduledAt} onChange={(event) => setScheduledAt(event.target.value)}
                    className="mt-1 block rounded border border-gray-300 bg-white px-2 py-1 text-sm" />
                </label> : <label className="block text-xs text-gray-600">
                  Resolution note
                  <textarea required maxLength={2000} value={note} onChange={(event) => setNote(event.target.value)}
                    className="mt-1 block w-full rounded border border-gray-300 bg-white px-2 py-1 text-sm" />
                </label>}
                <div className="flex gap-2">
                  <button type="submit" disabled={busy || loading} className={primaryClass}>{busy ? "Saving…" : "Save"}</button>
                  <button type="button" disabled={busy} className={buttonClass} onClick={() => setAction(null)}>Close</button>
                </div>
              </form>
            )}
          </article>
        );
      })}
    </section>
  );
}
