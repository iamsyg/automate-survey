import type { Page, ReviewAudit, ReviewDetail, ReviewStatus, ReviewSummary, ReviewUpdate } from "../types/review";

const date = "2026-12-28T10:00:00Z";
const pending = { status: "pending" as const, note: null, reviewer: null, decided_at: null, reviewed_at: null };
const summary: ReviewSummary = {
  survey_id: 1, survey_name: "Housing survey", survey_status: "active", ...pending,
  respondent_count: 2, record_count: 2, completed_records: 2, response_count: 2,
  pending_records: 2, reviewed_records: 0, verification_records: 0,
  discrepancy_count: 1, unresolved_clarifications: 1,
};
const people = [{ id: 1, name: "Alice", value: 32 }, { id: 2, name: "Bob", value: 35 }];
const detail: ReviewDetail = {
  summary,
  records: {
    items: people.map((person) => ({
      ...pending, call_session_id: person.id, respondent_id: person.id, respondent_name: person.name,
      call_type: "survey", call_status: "completed", scheduled_at: date,
      responses: [{
        id: person.id, survey_id: 1, respondent_id: person.id, respondent_name: person.name,
        respondent_group_id: null, call_session_id: person.id, question_id: 1,
        question_key: "age", question_text: "What is your age?", response_type: "integer",
        raw_transcript: String(person.value), extracted_value: { value: person.value },
        confirmed_value: { value: person.value }, confidence_score: null, source: "fixture",
        status: "confirmed", created_at: date, updated_at: date, corrections: [],
      }],
      transcript: [{ id: person.id, role: "respondent", content: String(person.value), created_at: date }],
    })),
    total: 2, page: 1, page_size: 10, pages: 1,
  },
  discrepancies: [{
    id: 1, survey_id: 1, respondent_group_id: null, respondent_group_name: null,
    question_id: 1, question_key: "age", question_text: "What is your age?",
    status: "needs_clarification", explanation: "Confirmed answers differ.",
    compared_values: people.map((person) => ({
      respondent_id: person.id, respondent_name: person.name, response_id: person.id, value: person.value,
    })), created_at: date, updated_at: date,
  }],
  clarifications: [{
    id: 1, respondent_id: 2, respondent_name: "Bob", reconciliation_id: 1,
    source_response_id: 2, answer_response_id: null, call_session_id: null,
    prompt: "Please clarify your answer to this question: What is your age?",
    status: "pending", resolution_note: null, created_at: date,
  }],
  audit: { items: [], total: 0, page: 1, page_size: 20, pages: 0 },
};

function pageItems<T>(items: T[], page: number, size: number): Page<T> {
  return { items: items.slice((page - 1) * size, page * size), total: items.length,
    page, page_size: size, pages: Math.ceil(items.length / size) };
}

export const mockReviewService = {
  async list(params: { status?: ReviewStatus; search?: string; page?: number; page_size?: number } = {}) {
    const matches = (!params.status || params.status === detail.summary.status) &&
      (!params.search || detail.summary.survey_name.toLowerCase().includes(params.search.toLowerCase()));
    return structuredClone(pageItems(matches ? [detail.summary] : [], params.page ?? 1, params.page_size ?? 20));
  },
  async get(id: number, page = 1, auditPage = 1): Promise<ReviewDetail> {
    if (id !== 1) throw new Error("Survey not found.");
    return structuredClone({ ...detail,
      records: pageItems(detail.records.items, page, 10),
      audit: pageItems(detail.audit.items, auditPage, 20),
    });
  },
  async update(id: number, data: ReviewUpdate): Promise<ReviewAudit> {
    if (id !== 1) throw new Error("Survey not found.");
    const target = data.call_session_id
      ? detail.records.items.find((record) => record.call_session_id === data.call_session_id) : detail.summary;
    if (!target) throw new Error("Record not found.");
    const now = new Date().toISOString();
    const audit: ReviewAudit = { id: detail.audit.items.length + 1, survey_id: id,
      call_session_id: data.call_session_id ?? null, previous_status: target.status,
      status: data.status, note: data.note?.trim() || null, reviewer: data.reviewer?.trim() || null, created_at: now };
    Object.assign(target, { status: data.status, note: audit.note, reviewer: audit.reviewer,
      decided_at: now, reviewed_at: data.status === "reviewed" ? now : null });
    detail.audit.items.unshift(audit);
    detail.summary.pending_records = detail.records.items.filter((r) => r.status === "pending").length;
    detail.summary.reviewed_records = detail.records.items.filter((r) => r.status === "reviewed").length;
    detail.summary.verification_records = detail.records.items.filter((r) => r.status === "needs_verification").length;
    return structuredClone(audit);
  },
};
