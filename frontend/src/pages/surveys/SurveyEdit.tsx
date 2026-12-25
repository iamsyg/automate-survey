import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import SurveyForm from "../../components/SurveyForm";
import { surveyService } from "../../services/surveyService";
import type { Survey, SurveyCreate } from "../../types/survey";

export default function SurveyEdit() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [survey, setSurvey] = useState<Survey | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    surveyService
      .get(Number(id))
      .then(setSurvey)
      .catch(() => setError("Survey not found."))
      .finally(() => setLoading(false));
  }, [id]);

  async function handleSubmit(data: SurveyCreate) {
    await surveyService.update(Number(id), data);
    navigate(`/surveys/${id}`);
  }

  if (loading) return <p className="text-sm text-gray-400">Loading…</p>;
  if (error) return <p className="text-sm text-red-500">{error}</p>;
  if (!survey) return null;

  return (
    <div>
      <h2 className="text-xl font-semibold mb-5">Edit Survey</h2>
      <SurveyForm
        initial={{
          name: survey.name,
          description: survey.description ?? undefined,
          survey_type: survey.survey_type,
          status: survey.status,
          default_language: survey.default_language,
        }}
        onSubmit={handleSubmit}
        onCancel={() => navigate(`/surveys/${id}`)}
        submitLabel="Save Changes"
      />
    </div>
  );
}
