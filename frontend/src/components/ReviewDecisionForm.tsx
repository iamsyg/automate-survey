import { useState } from "react";
import { reviewService } from "../services/reviewService";
import type { ReviewDecision, ReviewStatus } from "../types/review";

export const reviewStatusLabels: Record<ReviewStatus, string> = {
  pending: "Pending",
  reviewed: "Reviewed",
  needs_verification: "Needs verification",
};

export function ReviewBadge({ status }: { status: ReviewStatus }) {
  const colors = {
    pending: "bg-gray-100 text-gray-700",
    reviewed: "bg-green-100 text-green-800",
    needs_verification: "bg-amber-100 text-amber-800",
  };
  return <span className={`rounded-full px-2 py-1 text-xs font-medium ${colors[status]}`}>{reviewStatusLabels[status]}</span>;
}

export default function ReviewDecisionForm({ surveyId, callId, decision, onSaved }: {
  surveyId: number;
  callId?: number;
  decision: ReviewDecision;
  onSaved: () => void;
}) {
  const [status, setStatus] = useState<ReviewStatus>(decision.status);
  const [note, setNote] = useState("");
  const [reviewer, setReviewer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  async function submit() {
    setBusy(true);
    setError(null);
    setSaved(false);
    try {
      await reviewService.update(surveyId, { status, note: note.trim() || undefined,
        reviewer: reviewer.trim() || undefined, call_session_id: callId });
      setNote("");
      setSaved(true);
      onSaved();
    } catch (err) {
      const message = (err as { response?: { data?: { error?: unknown } } })?.response?.data?.error;
      setError(typeof message === "string" ? message : "Could not save the review decision.");
    } finally {
      setBusy(false);
    }
  }

  return <form className="space-y-3" onSubmit={(event) => { event.preventDefault(); void submit(); }}>
    <div className="flex flex-wrap gap-3">
      <label className="text-xs text-gray-600">Decision
        <select className="mt-1 block rounded border border-gray-300 bg-white px-2 py-1.5 text-sm" value={status}
          onChange={(event) => { setStatus(event.target.value as ReviewStatus); setSaved(false); }}>
          {Object.entries(reviewStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
      <label className="text-xs text-gray-600">Reviewer name (optional)
        <input className="mt-1 block rounded border border-gray-300 px-2 py-1.5 text-sm" maxLength={255}
          value={reviewer} onChange={(event) => setReviewer(event.target.value)} />
      </label>
    </div>
    <label className="block text-xs text-gray-600">Reviewer note (optional)
      <textarea className="mt-1 block w-full rounded border border-gray-300 px-2 py-1.5 text-sm" maxLength={2000}
        value={note} onChange={(event) => setNote(event.target.value)} />
    </label>
    <button type="submit" disabled={busy} className="rounded bg-blue-700 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50">
      {busy ? "Saving…" : "Save decision"}
    </button>
    {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
    {saved && <p role="status" className="text-sm text-green-700">Decision saved.</p>}
  </form>;
}
