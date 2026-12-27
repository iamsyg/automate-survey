import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import CallHistory from "../components/CallHistory";
import { callService } from "../services/callService";
import { respondentService } from "../services/respondentService";
import { surveyService } from "../services/surveyService";
import type { Respondent, RespondentGroup } from "../types/respondent";
import type { Survey } from "../types/survey";
import type { CallType } from "../types/call";

export default function Calls() {
  const [searchParams] = useSearchParams();
  const [surveys, setSurveys] = useState<Survey[]>([]);
  const [surveyId, setSurveyId] = useState<number | "">(Number(searchParams.get("survey_id")) || "");
  const [targetType, setTargetType] = useState<"respondent" | "group">("respondent");
  const [respondents, setRespondents] = useState<Respondent[]>([]);
  const [groups, setGroups] = useState<RespondentGroup[]>([]);
  const [targetId, setTargetId] = useState<number | "">(Number(searchParams.get("respondent_id")) || "");
  const [callType, setCallType] = useState<CallType>("survey");
  const [scheduledAt, setScheduledAt] = useState("");
  const [loadingTargets, setLoadingTargets] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    surveyService.list(1, 100).then((result) => setSurveys(result.items)).catch(() => setError("Could not load surveys."));
  }, []);
  useEffect(() => {
    if (!surveyId) { setRespondents([]); setGroups([]); return; }
    setLoadingTargets(true);
    Promise.all([respondentService.list(surveyId), respondentService.listGroups(surveyId)])
      .then(([people, groupList]) => { setRespondents(people); setGroups(groupList); })
      .catch(() => setError("Could not load respondents and groups."))
      .finally(() => setLoadingTargets(false));
  }, [surveyId]);

  async function schedule(event: React.FormEvent) {
    event.preventDefault(); setError(null);
    if (!surveyId || !targetId || !scheduledAt) { setError("Choose a survey, target, and date and time."); return; }
    setSubmitting(true);
    try {
      await callService.create({ survey_id: surveyId, ...(targetType === "respondent" ? { respondent_id: Number(targetId) } : { respondent_group_id: Number(targetId) }), call_type: callType, scheduled_at: new Date(scheduledAt).toISOString() });
      setTargetId(""); setScheduledAt(""); setRefreshKey((value) => value + 1);
    } catch (err: unknown) {
      const data = (err as { response?: { data?: { error?: string; detail?: string } } })?.response?.data;
      setError(data?.error ?? (typeof data?.detail === "string" ? data.detail : "Could not schedule the call."));
    } finally { setSubmitting(false); }
  }

  const choices = targetType === "respondent" ? respondents : groups;
  const targetLabel = targetType === "respondent" ? "Respondent" : "Group";
  return <div className="max-w-4xl space-y-8">
    <div><h2 className="text-xl font-semibold">Browser sessions</h2><p className="mt-1 text-sm text-gray-500">Schedule a browser voice session, then share its respondent invite link from the session history.</p></div>
    <section className="rounded-lg border border-gray-200 bg-white p-5">
      <h3 className="mb-4 font-semibold">Schedule a browser session</h3>
      {error && <p role="alert" className="mb-4 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      <form onSubmit={schedule} className="grid gap-4 sm:grid-cols-2">
        <label className="text-sm font-medium text-gray-700">Survey<select required value={surveyId} onChange={(e) => { setSurveyId(Number(e.target.value) || ""); setTargetId(""); }} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 font-normal"><option value="">Select a survey…</option>{surveys.map((survey) => <option key={survey.id} value={survey.id}>{survey.name}</option>)}</select></label>
        <label className="text-sm font-medium text-gray-700">Call type<select value={callType} onChange={(e) => setCallType(e.target.value as CallType)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 font-normal"><option value="survey">Survey</option><option value="follow_up">Follow-up</option></select></label>
        <fieldset className="sm:col-span-2"><legend className="mb-2 text-sm font-medium text-gray-700">Call target</legend><div className="flex gap-4 text-sm">{(["respondent", "group"] as const).map((kind) => <label key={kind} className="flex items-center gap-2 capitalize"><input type="radio" checked={targetType === kind} onChange={() => { setTargetType(kind); setTargetId(""); }} />{kind}</label>)}</div></fieldset>
        <label className="text-sm font-medium text-gray-700">{targetLabel}<select required disabled={!surveyId || loadingTargets} value={targetId} onChange={(e) => setTargetId(Number(e.target.value) || "")} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 font-normal disabled:bg-gray-50"><option value="">{loadingTargets ? "Loading…" : `Select a ${targetLabel.toLowerCase()}…`}</option>{targetType === "respondent" ? (choices as Respondent[]).map((r) => <option key={r.id} value={r.id}>{r.full_name} · {r.phone_number}</option>) : (choices as RespondentGroup[]).map((g) => <option key={g.id} value={g.id}>{g.group_name}</option>)}</select></label>
        <label className="text-sm font-medium text-gray-700">Date and time<input required type="datetime-local" value={scheduledAt} onChange={(e) => setScheduledAt(e.target.value)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 font-normal" /></label>
        <div className="sm:col-span-2"><button disabled={submitting} className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50">{submitting ? "Scheduling…" : "Schedule browser session"}</button></div>
      </form>
    </section>
    <section><h3 className="mb-3 font-semibold">Call history</h3><CallHistory key={refreshKey} filters={{}} /></section>
  </div>;
}
