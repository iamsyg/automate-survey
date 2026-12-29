import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { surveyService } from "../../services/surveyService";
import type { Survey } from "../../types/survey";
import StatusBadge from "../../components/StatusBadge";
import SurveyRespondents from "./SurveyRespondents";
import SurveyResponses from "./SurveyResponses";
import SurveyReconciliation from "./SurveyReconciliation";
import CallHistory from "../../components/CallHistory";
import SurveyDocuments from "./SurveyDocuments";

type Tab = "details" | "respondents" | "responses" | "reconciliation" | "documents";

export default function SurveyDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [survey, setSurvey] = useState<Survey | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedTab = searchParams.get("tab");
  const tabs: Tab[] = ["details", "respondents", "responses", "reconciliation", "documents"];
  const tab: Tab = tabs.includes(requestedTab as Tab) ? requestedTab as Tab : "details";
  function setTab(next: Tab) {
    const params = new URLSearchParams(searchParams);
    params.set("tab", next);
    setSearchParams(params, { replace: true });
  }

  useEffect(() => {
    if (!id) return;
    surveyService
      .get(Number(id))
      .then(setSurvey)
      .catch(() => setError("Survey not found."))
      .finally(() => setLoading(false));
  }, [id]);

  async function handleDelete() {
    if (!survey) return;
    if (!confirm(`Delete "${survey.name}"? This cannot be undone.`)) return;
    setActionError(null);
    try {
      await surveyService.delete(survey.id);
      navigate("/surveys");
    } catch {
      setActionError("Failed to delete survey. Please try again.");
    }
  }

  if (loading) return <p className="text-sm text-gray-400">Loading…</p>;
  if (error) return <p className="text-sm text-red-500">{error}</p>;
  if (!survey) return null;

  return (
    <div className="max-w-3xl">
      {actionError && (
        <p role="alert" className="mb-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
          {actionError}
        </p>
      )}
      {/* Header */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/surveys" className="text-xs text-gray-400 hover:text-gray-600">← Surveys</Link>
          <h2 className="text-xl font-semibold mt-1">{survey.name}</h2>
        </div>
        <div className="flex gap-2">
          <Link to={`/surveys/${survey.id}/questionnaire`}
            className="px-3 py-2 text-sm border border-gray-300 rounded-md hover:bg-gray-50">
            Preview Questionnaire
          </Link>
          <Link to={`/surveys/${survey.id}/edit`}
            className="px-3 py-2 text-sm border border-gray-300 rounded-md hover:bg-gray-50">
            Edit
          </Link>
          <button onClick={handleDelete}
            className="px-3 py-2 text-sm border border-red-200 text-red-600 rounded-md hover:bg-red-50">
            Delete
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="mb-5 flex overflow-x-auto border-b border-gray-200">
        {tabs.map((t) => (
          <button key={t} onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium capitalize border-b-2 -mb-px transition-colors ${
              tab === t
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-gray-500 hover:text-gray-700"
            }`}>
            {t}
          </button>
        ))}
      </div>

      {/* Details tab */}
      {tab === "details" && (
        <div className="bg-white border border-gray-200 rounded-lg divide-y divide-gray-100">
          <Row label="Status"><StatusBadge status={survey.status} /></Row>
          <Row label="Type"><span className="capitalize">{survey.survey_type}</span></Row>
          <Row label="Default Language">{survey.default_language.toUpperCase()}</Row>
          <Row label="Description">
            {survey.description ?? <span className="text-gray-400 italic">None</span>}
          </Row>
          <Row label="Created">{new Date(survey.created_at).toLocaleString()}</Row>
          <Row label="Last Updated">{new Date(survey.updated_at).toLocaleString()}</Row>
          <div className="p-4"><h3 className="mb-3 text-sm font-semibold text-gray-700">Call history</h3><CallHistory filters={{ survey_id: survey.id }} compact /></div>
        </div>
      )}

      {/* Respondents tab */}
      {tab === "respondents" && <SurveyRespondents />}

      {/* Responses tab */}
      {tab === "responses" && <SurveyResponses />}

      {/* Reconciliation tab */}
      {tab === "reconciliation" && <SurveyReconciliation />}
      {tab === "documents" && <SurveyDocuments key={survey.id} surveyId={survey.id} />}
    </div>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex px-4 py-3 text-sm">
      <span className="w-40 text-gray-500 shrink-0">{label}</span>
      <span className="text-gray-900">{children}</span>
    </div>
  );
}
