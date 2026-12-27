import api from "./api";
import type { ReconciliationResult, ReconciliationListResult, ReconciliationStatus } from "../types/reconciliation";

export const reconciliationService = {
  listForSurvey(
    surveyId: number,
    params: {
      status?: ReconciliationStatus;
      respondent_group_id?: number;
      page?: number;
      page_size?: number;
    } = {}
  ): Promise<ReconciliationListResult> {
    return api
      .get<ReconciliationListResult>(`/api/surveys/${surveyId}/reconciliation`, { params })
      .then((r) => r.data);
  },

  get(id: number): Promise<ReconciliationResult> {
    return api
      .get<ReconciliationResult>(`/api/reconciliation/${id}`)
      .then((r) => r.data);
  },

  recalculate(surveyId: number): Promise<{ recalculated: number }> {
    return api
      .post<{ recalculated: number }>(`/api/surveys/${surveyId}/reconciliation/recalculate`)
      .then((r) => r.data);
  },
};
