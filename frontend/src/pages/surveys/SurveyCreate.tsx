import { useNavigate } from "react-router-dom";
import SurveyForm from "../../components/SurveyForm";
import { surveyService } from "../../services/surveyService";
import type { SurveyCreate } from "../../types/survey";

export default function SurveyCreate() {
  const navigate = useNavigate();

  async function handleSubmit(data: SurveyCreate) {
    const created = await surveyService.create(data);
    navigate(`/surveys/${created.id}`);
  }

  return (
    <div>
      <h2 className="text-xl font-semibold mb-5">New Survey</h2>
      <SurveyForm
        onSubmit={handleSubmit}
        onCancel={() => navigate("/surveys")}
        submitLabel="Create Survey"
      />
    </div>
  );
}
