import api from "./api";
import type { Page, ReviewAudit, ReviewDetail, ReviewStatus, ReviewSummary, ReviewUpdate } from "../types/review";
import { mockReviewService } from "../fixtures/reviews";

const useMock = import.meta.env.DEV && import.meta.env.VITE_USE_MOCK_RESPONSES === "true";

const liveReviewService = {
  list(params: { status?: ReviewStatus; search?: string; page?: number; page_size?: number } = {}): Promise<Page<ReviewSummary>> {
    return api.get<Page<ReviewSummary>>("/api/reviews", { params }).then((r) => r.data);
  },
  get(id: number, page = 1, auditPage = 1): Promise<ReviewDetail> {
    return api.get<ReviewDetail>(`/api/reviews/${id}`, {
      params: { page, page_size: 10, audit_page: auditPage, audit_page_size: 20 },
    }).then((r) => r.data);
  },
  update(id: number, data: ReviewUpdate): Promise<ReviewAudit> {
    return api.patch<ReviewAudit>(`/api/reviews/${id}`, data).then((r) => r.data);
  },
};

export const reviewService: typeof liveReviewService = useMock ? mockReviewService : liveReviewService;
