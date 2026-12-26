import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { reviewService } from "../services/reviewService";
import { respondentService } from "../services/respondentService";
import type { Respondent, RespondentGroup } from "../types/respondent";
import type { ReviewDetail, ReviewStatus, ReviewSummary } from "../types/review";

const statusLabels: Record<ReviewStatus, string> = {
  pending: "Pending review",
  reviewed: "Reviewed",
  needs_verification: "Needs verification",
};

function StatusPill({ status }: { status: ReviewStatus }) {
  const style = status === "reviewed" ? "bg-green-50 text-green-700" : status === "needs_verification" ? "bg-amber-50 text-amber-700" : "bg-blue-50 text-blue-700";
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${style}`}>{statusLabels[status]}</span>;
}

export default function ReviewDashboard() {
  const [reviews, setReviews] = useState<ReviewSummary[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<ReviewDetail | null>(null);
  const [respondents, setRespondents] = useState<Respondent[]>([]);
  const [groups, setGroups] = useState<RespondentGroup[]>([]);
  const [filter, setFilter] = useState<"all" | ReviewStatus>("all");
  const [search, setSearch] = useState("");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadReviews = useCallback(async () => {
    setLoading(true);
    try {
      const data = await reviewService.list();
      setReviews(data);
      if (selectedId !== null && !data.some((item) => item.survey_id === selectedId)) setSelectedId(null);
    } catch { setError("Could not load survey reviews."); }
    finally { setLoading(false); }
  }, [selectedId]);

  useEffect(() => { void loadReviews(); }, [loadReviews]);

  useEffect(() => {
    if (selectedId === null) { setDetail(null); setRespondents([]); setGroups([]); return; }
    let active = true;
    setDetailLoading(true); setError(null); setNotice(null);
    Promise.all([reviewService.get(selectedId), respondentService.list(selectedId), respondentService.listGroups(selectedId)])
      .then(([review, people, respondentGroups]) => {
        if (!active) return;
        setDetail(review); setNotes(review.reviewer_notes ?? ""); setRespondents(people); setGroups(respondentGroups);
      })
      .catch(() => { if (active) setError("Could not load the selected survey review."); })
      .finally(() => { if (active) setDetailLoading(false); });
    return () => { active = false; };
  }, [selectedId]);

  const visible = useMemo(() => reviews.filter((item) =>
    (filter === "all" || item.review_status === filter) &&
    item.survey_name.toLowerCase().includes(search.trim().toLowerCase())
  ), [reviews, filter, search]);
  const counts = useMemo(() => ({
    pending: reviews.filter((item) => item.review_status === "pending").length,
    reviewed: reviews.filter((item) => item.review_status === "reviewed").length,
    verification: reviews.filter((item) => item.review_status === "needs_verification").length,
  }), [reviews]);

  async function saveReview(status?: ReviewStatus) {
    if (!detail) return;
    setSaving(true); setError(null); setNotice(null);
    try {
      const updated = await reviewService.update(detail.survey_id, {
        ...(status ? { status } : {}), reviewer_notes: notes.trim() || null,
      });
      setDetail(updated); setNotes(updated.reviewer_notes ?? "");
      await loadReviews();
      setNotice(status ? `Review saved as “${statusLabels[status]}”.` : "Reviewer note saved.");
    } catch { setError("Could not save the review. Please try again."); }
    finally { setSaving(false); }
  }

  return <div className="space-y-6">
    <div>
      <h2 className="text-xl font-semibold">Survey review</h2>
      <p className="mt-1 text-sm text-gray-500">Review survey records, record a decision, and keep each review update in the audit history.</p>
    </div>

    <section aria-label="Review totals" className="grid gap-3 sm:grid-cols-3">
      <Metric label="Pending review" value={counts.pending} tone="blue" />
      <Metric label="Reviewed" value={counts.reviewed} tone="green" />
      <Metric label="Needs verification" value={counts.verification} tone="amber" />
    </section>

    {error && <p role="alert" className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
    {notice && <p role="status" className="rounded border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-700">{notice}</p>}

    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(360px,1fr)]">
      <section className="min-w-0 rounded-lg border border-gray-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-4">
          <h3 className="font-semibold">Survey records</h3>
          <select aria-label="Filter reviews" value={filter} onChange={(e) => setFilter(e.target.value as "all" | ReviewStatus)} className="rounded-md border border-gray-300 px-2 py-1.5 text-sm">
            <option value="all">All statuses</option><option value="pending">Pending</option><option value="reviewed">Reviewed</option><option value="needs_verification">Needs verification</option>
          </select>
        </div>
        <div className="border-b border-gray-100 p-3"><input aria-label="Search surveys" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search surveys…" className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm" /></div>
        {loading ? <p className="p-4 text-sm text-gray-500">Loading reviews…</p> : visible.length === 0 ? <p className="p-4 text-sm text-gray-500">No surveys match this filter.</p> : (
          <ul className="divide-y divide-gray-100">
            {visible.map((item) => <li key={item.survey_id}>
              <button onClick={() => setSelectedId(item.survey_id)} aria-pressed={selectedId === item.survey_id} className={`w-full p-4 text-left hover:bg-gray-50 ${selectedId === item.survey_id ? "bg-blue-50/60" : ""}`}>
                <span className="flex flex-wrap items-center justify-between gap-2"><span className="font-medium text-gray-900">{item.survey_name}</span><StatusPill status={item.review_status} /></span>
                <span className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500"><span>Survey: <span className="capitalize">{item.survey_status}</span></span><span>{item.respondent_count} respondents</span><span>{item.respondent_group_count} groups</span></span>
                {item.reviewer_notes && <span className="mt-2 block truncate text-xs text-gray-500">Note: {item.reviewer_notes}</span>}
              </button>
            </li>)}
          </ul>
        )}
      </section>

      <section className="min-w-0 rounded-lg border border-gray-200 bg-white">
        {!selectedId ? <div className="p-8 text-center text-sm text-gray-500">Select a survey to inspect its respondent roster and review history.</div> : detailLoading || !detail ? <div className="p-5 text-sm text-gray-500">Loading survey record…</div> : <div className="divide-y divide-gray-100">
          <div className="p-5">
            <div className="flex flex-wrap items-start justify-between gap-2"><div><h3 className="text-lg font-semibold">{detail.survey_name}</h3><p className="mt-1 text-sm text-gray-500">Survey status: <span className="capitalize">{detail.survey_status}</span></p></div><StatusPill status={detail.review_status} /></div>
            <div className="mt-4 flex flex-wrap gap-2"><Link to={`/surveys/${detail.survey_id}`} className="rounded border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50">Open survey</Link><Link to={`/calls?survey_id=${detail.survey_id}`} className="rounded border border-gray-300 px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50">View call history</Link></div>
          </div>
          <div className="p-5">
            <h4 className="font-medium">Respondents and groups</h4>
            {respondents.length === 0 ? <p className="mt-2 text-sm text-gray-500">No respondents have been registered.</p> : <ul className="mt-3 divide-y divide-gray-100">{respondents.map((person) => <li key={person.id} className="flex flex-wrap justify-between gap-2 py-2 text-sm"><span>{person.full_name}</span><span className="text-xs text-gray-500">{person.status.replace("_", " ")} · {person.preferred_language.toUpperCase()}</span></li>)}</ul>}
            {groups.length > 0 && <p className="mt-3 text-xs text-gray-500">Groups: {groups.map((group) => `${group.group_name} (${group.members.length})`).join(" · ")}</p>}
          </div>
          <div className="p-5">
            <h4 className="font-medium">Responses and discrepancies</h4>
            <p className="mt-2 rounded-md border border-dashed border-gray-300 bg-gray-50 p-3 text-sm text-gray-600">Structured answers and reconciliation discrepancies aren’t available in this branch yet. They’ll appear here after the response extraction and reconciliation stages are merged.</p>
          </div>
          <div className="p-5">
            <h4 className="font-medium">Reviewer notes</h4>
            <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} maxLength={10000} placeholder="Add a review note…" className="mt-3 w-full rounded-md border border-gray-300 px-3 py-2 text-sm" />
            <div className="mt-3 flex flex-wrap gap-2">
              <button disabled={saving} onClick={() => void saveReview("reviewed")} className="rounded-md bg-green-700 px-3 py-2 text-xs font-medium text-white hover:bg-green-800 disabled:opacity-50">Mark reviewed</button>
              <button disabled={saving} onClick={() => void saveReview("needs_verification")} className="rounded-md bg-amber-600 px-3 py-2 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50">Needs verification</button>
              <button disabled={saving} onClick={() => void saveReview()} className="rounded-md border border-gray-300 px-3 py-2 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50">Save note</button>
            </div>
          </div>
          <div className="p-5">
            <h4 className="font-medium">Review audit history</h4>
            {detail.review_history.length === 0 ? <p className="mt-2 text-sm text-gray-500">No review actions recorded yet.</p> : <ol className="mt-3 space-y-3">{detail.review_history.map((entry) => <li key={entry.id} className="border-l-2 border-gray-200 pl-3"><div className="flex flex-wrap items-center justify-between gap-2"><StatusPill status={entry.status} /><time className="text-xs text-gray-500">{new Date(entry.reviewed_at).toLocaleString()}</time></div>{entry.reviewer_notes && <p className="mt-1 whitespace-pre-wrap text-sm text-gray-700">{entry.reviewer_notes}</p>}</li>)}</ol>}
          </div>
          <div className="p-5"><h4 className="font-medium">Clarification history</h4><p className="mt-2 text-sm text-gray-500">No clarification records are available yet.</p></div>
        </div>}
      </section>
    </div>
  </div>;
}

function Metric({ label, value, tone }: { label: string; value: number; tone: "blue" | "green" | "amber" }) {
  const styles = { blue: "border-blue-100 bg-blue-50 text-blue-800", green: "border-green-100 bg-green-50 text-green-800", amber: "border-amber-100 bg-amber-50 text-amber-800" };
  return <div className={`rounded-lg border p-4 ${styles[tone]}`}><p className="text-xs font-medium">{label}</p><p className="mt-1 text-2xl font-semibold">{value}</p></div>;
}
