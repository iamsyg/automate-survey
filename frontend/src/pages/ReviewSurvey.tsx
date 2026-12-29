import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import ReviewDecisionForm, { ReviewBadge } from "../components/ReviewDecisionForm";
import { reviewService } from "../services/reviewService";
import type { ReviewDetail, ReviewRecord } from "../types/review";

function dateText(value: string | null) {
  return value ? new Date(value).toLocaleString() : "—";
}

function valueText(value: string | number | boolean | null | undefined) {
  return value == null ? "No answer" : String(value);
}

function RecordEvidence({ record, surveyId, onSaved }: { record: ReviewRecord; surveyId: number; onSaved: () => void }) {
  return <details className="rounded-lg border border-gray-200 bg-white p-4">
    <summary className="cursor-pointer">
      <span className="font-medium">{record.respondent_name} · Session #{record.call_session_id}</span>
      <span className="ml-2"><ReviewBadge status={record.status} /></span>
      <span className="ml-2 text-xs text-gray-500">{record.call_type.replace(/_/g, " ")} · {record.call_status}</span>
    </summary>
    <div className="mt-4 space-y-4">
      <p className="text-xs text-gray-500">Scheduled {dateText(record.scheduled_at)} · Reviewed {dateText(record.reviewed_at)}</p>
      {record.note && <p className="text-sm text-gray-700">Latest note: {record.note}</p>}
      <section className="space-y-2">
        <h4 className="text-sm font-semibold">Responses</h4>
        {record.responses.length === 0 && <p className="text-sm text-gray-500">No structured responses for this session.</p>}
        {record.responses.map((response) => <div key={response.id} className="space-y-1 rounded bg-gray-50 p-3 text-sm">
          <p className="font-medium">{response.question_text}</p>
          <p>Answer · {valueText((response.confirmed_value ?? response.extracted_value).value)} <span className="text-xs text-gray-500">({response.status})</span></p>
          <p className="text-xs text-gray-500">Response #{response.id} · Question {response.question_key} · {response.source}</p>
          <p className="text-xs text-gray-600">Source transcript: {response.raw_transcript || "Unavailable"}</p>
          {response.corrections.map((correction) => <p key={correction.id} className="text-xs text-gray-600">
            Correction #{correction.id} · {valueText(correction.previous_value?.value)} → {valueText(correction.corrected_value.value)}
            {correction.note && ` · ${correction.note}`} · {dateText(correction.created_at)}
          </p>)}
        </div>)}
      </section>
      <details className="text-sm">
        <summary className="cursor-pointer font-medium">Session transcript ({record.transcript.length} messages)</summary>
        {record.transcript.length === 0 && <p className="mt-2 text-gray-500">No transcript messages available.</p>}
        <ol className="mt-2 space-y-2">
          {record.transcript.map((message) => <li key={message.id} className="rounded bg-gray-50 p-2">
            <span className="font-medium capitalize">{message.role}</span> · {dateText(message.created_at)}
            <p className="text-gray-700">{message.content}</p>
            {message.english_text && message.english_text !== message.content &&
              <p className="mt-1 text-xs text-gray-500">English · {message.english_text}</p>}
          </li>)}
        </ol>
      </details>
      <section className="border-t border-gray-100 pt-3">
        <h4 className="mb-2 text-sm font-semibold">Record decision</h4>
        <ReviewDecisionForm key={record.decided_at ?? "initial"} surveyId={surveyId} callId={record.call_session_id}
          decision={record} onSaved={onSaved} />
      </section>
    </div>
  </details>;
}

export default function ReviewSurvey() {
  const { surveyId } = useParams<{ surveyId: string }>();
  const id = Number(surveyId);
  const [data, setData] = useState<ReviewDetail | null>(null);
  const [page, setPage] = useState(1);
  const [auditPage, setAuditPage] = useState(1);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [notice, setNotice] = useState(false);

  useEffect(() => {
    let active = true;
    if (!Number.isInteger(id) || id < 1) {
      setError(true); setLoading(false);
      return;
    }
    setLoading(true); setError(false);
    reviewService.get(id, page, auditPage)
      .then((result) => { if (active) setData(result); })
      .catch(() => { if (active) setError(true); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [id, page, auditPage, revision]);

  function saved() { setNotice(true); setRevision((n) => n + 1); }
  const current = data?.summary.survey_id === id ? data : null;

  return <div className="mx-auto max-w-5xl space-y-5">
    <Link to="/review" className="text-sm text-blue-700 hover:underline">← Review dashboard</Link>
    {loading && !current && <p className="text-sm text-gray-500">Loading survey review…</p>}
    {error && <p role="alert" className="text-sm text-red-700">Could not load this review. <button className="underline" onClick={() => setRevision((n) => n + 1)}>Retry</button></p>}
    {notice && <p role="status" className="text-sm text-green-700">Review decision saved.</p>}
    {current && !error && <>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="text-xl font-semibold">{current.summary.survey_name}</h2>
          <p className="text-sm text-gray-600">Survey {current.summary.survey_status} · {current.summary.respondent_count} respondents</p></div>
        <button className="rounded border border-gray-300 px-3 py-1.5 text-sm" disabled={loading}
          onClick={() => setRevision((n) => n + 1)}>Refresh</button>
      </header>
      <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
        {[
          ["Sessions completed", `${current.summary.completed_records}/${current.summary.record_count}`],
          ["Responses", current.summary.response_count],
          ["Discrepancies", current.summary.discrepancy_count],
          ["Open clarifications", current.summary.unresolved_clarifications],
        ].map(([label, value]) => <div key={label} className="rounded border border-gray-200 bg-white p-3">
          <p className="text-xs text-gray-500">{label}</p><p className="text-lg font-semibold">{value}</p>
        </div>)}
      </div>
      <section className="space-y-3 rounded-lg border border-gray-200 bg-white p-4">
        <div className="flex items-center gap-2"><h3 className="font-semibold">Survey decision</h3><ReviewBadge status={current.summary.status} /></div>
        {current.summary.note && <p className="text-sm text-gray-700">Latest note: {current.summary.note}</p>}
        <p className="text-xs text-gray-500">Reviewed {dateText(current.summary.reviewed_at)}</p>
        <ReviewDecisionForm key={current.summary.decided_at ?? "initial"} surveyId={id} decision={current.summary} onSaved={saved} />
      </section>
      <section className="space-y-3">
        <h3 className="font-semibold">Discrepancies</h3>
        {current.discrepancies.length === 0 && <p className="text-sm text-gray-500">No outstanding comparison discrepancies.</p>}
        {current.discrepancies.map((item) => <article key={item.id} className="rounded border border-amber-200 bg-amber-50 p-3 text-sm">
          <p className="font-medium">{item.question_text} · {item.status.replace(/_/g, " ")}</p>
          <p className="text-gray-700">{item.explanation}</p>
          {item.compared_values.map((person) => <p key={person.respondent_id} className="text-xs text-gray-700">
            {person.respondent_name} · {valueText(person.value)} {person.response_id && `· Response #${person.response_id}`}
          </p>)}
        </article>)}
      </section>
      <section className="space-y-3">
        <h3 className="font-semibold">Clarification history</h3>
        {current.clarifications.length === 0 && <p className="text-sm text-gray-500">No clarification requests.</p>}
        {current.clarifications.map((item) => <article key={item.id} className="rounded border border-gray-200 bg-white p-3 text-sm">
          <p className="font-medium">{item.respondent_name} · {item.status} · Request #{item.id}</p>
          <p>{item.prompt}</p>
          <p className="text-xs text-gray-500">Original {item.source_response_id ? `#${item.source_response_id}` : "unavailable"} · Follow-up {item.answer_response_id ? `#${item.answer_response_id}` : "unavailable"} · {dateText(item.created_at)}</p>
          {item.resolution_note && <p className="text-xs text-gray-600">{item.resolution_note}</p>}
        </article>)}
        <Link to={`/surveys/${id}`} className="text-sm text-blue-700 hover:underline">Open survey to manage reconciliation and clarifications</Link>
      </section>
      <section className="space-y-3">
        <h3 className="font-semibold">Respondent records</h3>
        {current.records.items.length === 0 && <p className="text-sm text-gray-500">No sessions recorded.</p>}
        {current.records.items.map((record) => <RecordEvidence key={record.call_session_id} record={record} surveyId={id} onSaved={saved} />)}
        {current.records.pages > 1 && <div className="flex gap-3 text-sm">
          <button disabled={loading || page <= 1} onClick={() => setPage(page - 1)} className="disabled:opacity-40">Previous</button>
          <span>Page {page} of {current.records.pages}</span>
          <button disabled={loading || page >= current.records.pages} onClick={() => setPage(page + 1)} className="disabled:opacity-40">Next</button>
        </div>}
      </section>
      <section className="space-y-2 rounded-lg border border-gray-200 bg-white p-4">
        <h3 className="font-semibold">Review audit history</h3>
        {current.audit.items.length === 0 && <p className="text-sm text-gray-500">No decisions recorded.</p>}
        {current.audit.items.map((entry) => <div key={entry.id} className="border-t border-gray-100 py-2 text-sm">
          <p>{entry.call_session_id ? `Session #${entry.call_session_id}` : "Survey"} · {entry.previous_status.replace(/_/g, " ")} → {entry.status.replace(/_/g, " ")}</p>
          <p className="text-xs text-gray-500">{entry.reviewer || "Unnamed reviewer"} · {dateText(entry.created_at)}</p>
          {entry.note && <p className="text-gray-700">{entry.note}</p>}
        </div>)}
        {current.audit.pages > 1 && <div className="flex gap-3 text-sm">
          <button disabled={loading || auditPage <= 1} onClick={() => setAuditPage(auditPage - 1)} className="disabled:opacity-40">Previous</button>
          <span>Page {auditPage} of {current.audit.pages}</span>
          <button disabled={loading || auditPage >= current.audit.pages} onClick={() => setAuditPage(auditPage + 1)} className="disabled:opacity-40">Next</button>
        </div>}
      </section>
    </>}
  </div>;
}
