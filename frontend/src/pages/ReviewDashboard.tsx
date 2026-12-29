import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ReviewBadge, reviewStatusLabels } from "../components/ReviewDecisionForm";
import { reviewService } from "../services/reviewService";
import type { Page, ReviewStatus, ReviewSummary } from "../types/review";

export default function ReviewDashboard() {
  const [data, setData] = useState<Page<ReviewSummary> | null>(null);
  const [status, setStatus] = useState<ReviewStatus | "all">("all");
  const [input, setInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(false);
    reviewService.list({ status: status === "all" ? undefined : status, search: search || undefined, page })
      .then((result) => { if (active) setData(result); })
      .catch(() => { if (active) setError(true); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [status, search, page, revision]);

  return <div className="mx-auto max-w-5xl space-y-5">
    <div className="flex items-center justify-between gap-3">
      <div><h2 className="text-xl font-semibold">Survey review dashboard</h2>
        <p className="text-sm text-gray-600">Review collected records, discrepancies and clarification requests.</p></div>
      <button className="rounded border border-gray-300 px-3 py-1.5 text-sm" onClick={() => setRevision((n) => n + 1)}>Refresh</button>
    </div>
    <form className="flex flex-wrap items-end gap-3" onSubmit={(event) => {
      event.preventDefault(); setPage(1); setSearch(input.trim());
    }}>
      <label className="text-xs text-gray-600">Survey name
        <input className="mt-1 block rounded border border-gray-300 bg-white px-3 py-1.5 text-sm"
          value={input} onChange={(event) => setInput(event.target.value)} />
      </label>
      <label className="text-xs text-gray-600">Review status
        <select className="mt-1 block rounded border border-gray-300 bg-white px-2 py-1.5 text-sm" value={status}
          onChange={(event) => { setStatus(event.target.value as ReviewStatus | "all"); setPage(1); }}>
          <option value="all">All statuses</option>
          {Object.entries(reviewStatusLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
      <button type="submit" className="rounded border border-gray-300 px-3 py-1.5 text-sm">Search</button>
    </form>
    {loading && <p className="text-sm text-gray-500">Loading reviews…</p>}
    {error && <p role="alert" className="text-sm text-red-700">Could not load reviews. <button className="underline" onClick={() => setRevision((n) => n + 1)}>Retry</button></p>}
    {!loading && !error && data?.items.length === 0 && <p className="text-sm text-gray-500">No surveys match this view.</p>}
    {!loading && !error && data?.items.map((survey) => <article key={survey.survey_id} className="space-y-3 rounded-lg border border-gray-200 bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link className="font-semibold text-blue-700 hover:underline" to={`/review/${survey.survey_id}`}>{survey.survey_name}</Link>
        <ReviewBadge status={survey.status} />
      </div>
      <p className="text-sm text-gray-600">Survey {survey.survey_status} · {survey.completed_records}/{survey.record_count} sessions completed · {survey.response_count} responses</p>
      <p className="text-sm text-gray-600">{survey.pending_records} pending records · {survey.verification_records} needing verification · {survey.discrepancy_count} discrepancies · {survey.unresolved_clarifications} unresolved clarifications</p>
    </article>)}
    {!loading && !error && data && data.pages > 1 && <div className="flex items-center gap-3 text-sm">
      <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="disabled:opacity-40">Previous</button>
      <span>Page {page} of {data.pages}</span>
      <button disabled={page >= data.pages} onClick={() => setPage(page + 1)} className="disabled:opacity-40">Next</button>
    </div>}
  </div>;
}
