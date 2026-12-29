import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { surveyService } from "../services/surveyService";
import type { SurveyListResponse } from "../types/survey";

export default function RespondentDirectory() {
  const [data, setData] = useState<SurveyListResponse | null>(null);
  const [page, setPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    setLoading(true); setError(false);
    surveyService.list(page).then((result) => { if (active) setData(result); })
      .catch(() => { if (active) setError(true); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [page, revision]);
  return <div className="max-w-3xl space-y-4">
    <h2 className="text-xl font-semibold">Respondents</h2>
    <p className="text-sm text-gray-600">Select a survey to manage its respondents and groups.</p>
    {loading && <p className="text-sm text-gray-500">Loading surveys…</p>}
    {error && <p role="alert" className="text-sm text-red-700">Could not load surveys. <button className="underline" onClick={() => setRevision((n) => n + 1)}>Retry</button></p>}
    {!loading && !error && data?.items.length === 0 && <p className="text-sm text-gray-500">Create a survey to register respondents.</p>}
    {!loading && !error && data?.items.map((survey) => <Link key={survey.id} to={`/surveys/${survey.id}?tab=respondents`}
      className="block rounded-lg border border-gray-200 bg-white p-4 text-sm font-medium text-blue-700 hover:underline">{survey.name}</Link>)}
    {!loading && !error && data && data.pages > 1 && <div className="flex gap-3 text-sm">
      <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="disabled:opacity-40">Previous</button>
      <span>Page {page} of {data.pages}</span>
      <button disabled={page >= data.pages} onClick={() => setPage(page + 1)} className="disabled:opacity-40">Next</button>
    </div>}
  </div>;
}
