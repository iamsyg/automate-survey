import api from "./api";
import type { ReviewDetail, ReviewStatus, ReviewSummary } from "../types/review";

export const reviewService = {
  list(status?: ReviewStatus): Promise<ReviewSummary[]> {
    return api.get<ReviewSummary[]>("/api/reviews", { params: status ? { status } : {} }).then((r) => r.data);
  },
  get(surveyId: number): Promise<ReviewDetail> {
    return api.get<ReviewDetail>(`/api/reviews/${surveyId}`).then((r) => r.data);
  },
  update(surveyId: number, data: { status?: ReviewStatus; reviewer_notes?: string | null }): Promise<ReviewDetail> {
    return api.patch<ReviewDetail>(`/api/reviews/${surveyId}`, data).then((r) => r.data);
  },
};
