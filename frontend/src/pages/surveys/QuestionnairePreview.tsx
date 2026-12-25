import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { questionnaireService } from "../../services/questionnaireService";
import type {
  Questionnaire,
  QuestionnaireQuestion,
} from "../../types/questionnaire";

export default function QuestionnairePreview() {
  const { id } = useParams<{ id: string }>();
  const [questionnaire, setQuestionnaire] = useState<Questionnaire | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      setError("Survey ID is missing.");
      setLoading(false);
      return;
    }

    questionnaireService
      .getForSurvey(Number(id))
      .then(setQuestionnaire)
      .catch(() => setError("Failed to load the questionnaire."))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <p className="text-sm text-gray-400">Loading questionnaire…</p>;
  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>;
  if (!questionnaire) return null;

  const surveyQuestions = questionnaire.questions.filter(
    (question) => question.applicable_to === "survey",
  );
  const respondentQuestions = questionnaire.questions.filter(
    (question) => question.applicable_to === "respondent",
  );

  return (
    <div className="max-w-3xl">
      <Link to={`/surveys/${id}`} className="text-xs text-gray-400 hover:text-gray-600">
        ← Back to survey
      </Link>
      <h2 className="text-xl font-semibold mt-2">{questionnaire.name}</h2>
      {questionnaire.description && (
        <p className="text-sm text-gray-500 mt-2 mb-6">{questionnaire.description}</p>
      )}

      <QuestionSection title="Survey-level questions" questions={surveyQuestions} />
      <QuestionSection title="Respondent-level questions" questions={respondentQuestions} />
    </div>
  );
}

function QuestionSection({
  title,
  questions,
}: {
  title: string;
  questions: QuestionnaireQuestion[];
}) {
  return (
    <section className="mb-8">
      <h3 className="font-semibold text-gray-800 mb-3">{title}</h3>
      {questions.length === 0 ? (
        <p className="text-sm text-gray-400">No questions in this section.</p>
      ) : (
        <ol className="space-y-3">
          {questions.map((question) => (
            <li
              key={question.id}
              className="bg-white border border-gray-200 rounded-lg p-4"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {question.display_order}. {question.question_text}
                    {question.required && <span className="text-red-500"> *</span>}
                  </p>
                  <p className="text-xs text-gray-400 mt-1">Key: {question.question_key}</p>
                </div>
                <span className="shrink-0 rounded bg-gray-100 px-2 py-1 text-xs capitalize text-gray-600">
                  {question.response_type}
                </span>
              </div>
              <ValidationRules question={question} />
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

function ValidationRules({ question }: { question: QuestionnaireQuestion }) {
  const rules = question.validation_rules;
  const details =
    question.response_type === "choice" && Array.isArray(rules.choices)
      ? `Choices: ${rules.choices.join(", ")}`
      : question.response_type === "integer"
        ? [
            rules.min !== undefined ? `Minimum: ${rules.min}` : null,
            rules.max !== undefined ? `Maximum: ${rules.max}` : null,
          ].filter(Boolean).join(" · ")
        : question.response_type === "text"
          ? [
              rules.min_length !== undefined ? `Min length: ${rules.min_length}` : null,
              rules.max_length !== undefined ? `Max length: ${rules.max_length}` : null,
            ].filter(Boolean).join(" · ")
          : "No additional rules";

  return <p className="text-xs text-gray-500 mt-3">Validation: {details || "No additional rules"}</p>;
}
