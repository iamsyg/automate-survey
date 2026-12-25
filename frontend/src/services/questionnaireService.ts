import api from "./api";
import type { Questionnaire } from "../types/questionnaire";

export const questionnaireService = {
  getForSurvey(surveyId: number): Promise<Questionnaire> {
    return api
      .get<Questionnaire>(`/api/surveys/${surveyId}/questionnaire`)
      .then((response) => response.data);
  },

  get(questionnaireId: number): Promise<Questionnaire> {
    return api
      .get<Questionnaire>(`/api/questionnaires/${questionnaireId}`)
      .then((response) => response.data);
  },
};
