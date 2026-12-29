import api from "./api";
import type { Clarification, ClarificationList } from "../types/clarification";

export const clarificationService = {
  async listForResult(surveyId: number, resultId: number): Promise<Clarification[]> {
    const items: Clarification[] = [];
    let page = 1;
    let pages = 1;
    do {
      const { data } = await api.get<ClarificationList>(`/api/surveys/${surveyId}/clarifications`, {
        params: { reconciliation_id: resultId, page, page_size: 100 },
      });
      items.push(...data.items);
      pages = data.pages;
      page += 1;
    } while (page <= pages);
    return items;
  },
  create(resultId: number, respondentId: number): Promise<Clarification> {
    return api.post<Clarification>(`/api/reconciliation/${resultId}/clarifications`, { respondent_id: respondentId }).then((r) => r.data);
  },
  schedule(id: number, scheduledAt: string): Promise<Clarification> {
    return api.post<Clarification>(`/api/clarifications/${id}/schedule`, { scheduled_at: scheduledAt }).then((r) => r.data);
  },
  cancel(id: number): Promise<Clarification> {
    return api.post<Clarification>(`/api/clarifications/${id}/cancel`).then((r) => r.data);
  },
  resolve(id: number, note: string): Promise<Clarification> {
    return api.post<Clarification>(`/api/clarifications/${id}/resolve`, { note }).then((r) => r.data);
  },
};
