import api from "./api";
import type { Survey, SurveyCreate, SurveyUpdate, SurveyListResponse } from "../types/survey";

export const surveyService = {
  list(page = 1, pageSize = 20, search?: string): Promise<SurveyListResponse> {
    const params: Record<string, unknown> = { page, page_size: pageSize };
    if (search) params.search = search;
    return api.get<SurveyListResponse>("/api/surveys", { params }).then((r) => r.data);
  },

  get(id: number): Promise<Survey> {
    return api.get<Survey>(`/api/surveys/${id}`).then((r) => r.data);
  },

  create(data: SurveyCreate): Promise<Survey> {
    return api.post<Survey>("/api/surveys", data).then((r) => r.data);
  },

  update(id: number, data: SurveyUpdate): Promise<Survey> {
    return api.patch<Survey>(`/api/surveys/${id}`, data).then((r) => r.data);
  },

  delete(id: number): Promise<void> {
    return api.delete(`/api/surveys/${id}`).then(() => undefined);
  },
};
