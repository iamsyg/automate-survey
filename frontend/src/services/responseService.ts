import api from "./api";
import type {
  SurveyResponse,
  SurveyResponseListResult,
  ResponseCorrection,
} from "../types/response";

export const responseService = {
  listForSurvey(
    surveyId: number,
    params: {
      respondent_id?: number;
      call_session_id?: number;
      question_key?: string;
      page?: number;
      page_size?: number;
    } = {}
  ): Promise<SurveyResponseListResult> {
    return api
      .get<SurveyResponseListResult>(`/api/surveys/${surveyId}/responses`, { params })
      .then((r) => r.data);
  },

  get(id: number): Promise<SurveyResponse> {
    return api.get<SurveyResponse>(`/api/responses/${id}`).then((r) => r.data);
  },

  correct(id: number, data: ResponseCorrection): Promise<SurveyResponse> {
    return api
      .patch<SurveyResponse>(`/api/responses/${id}/correct`, data)
      .then((r) => r.data);
  },
};
