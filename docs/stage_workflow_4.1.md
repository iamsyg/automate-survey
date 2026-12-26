# Stage 4.1 — Implementation Workflow

## Feature: Survey Review Dashboard

### List Survey Reviews

- **API:** `GET /api/reviews`

1. `ReviewDashboard` requests survey review summaries through `reviewService.list()`.
2. `review_service.list_reviews()` loads surveys and their latest audit entries.
3. The service returns each survey's status, respondent count, group count, and latest review state.
4. A survey without review events is returned as `pending` without inserting a database row.
5. The dashboard displays totals, status filters, search, and survey records.

### Open a Survey Review

- **APIs:** `GET /api/reviews/{survey_id}`, `GET /api/surveys/{survey_id}/respondents`, `GET /api/surveys/{survey_id}/groups`

1. The reviewer selects a survey in `ReviewDashboard`.
2. The page fetches the review detail, respondent list, and respondent groups.
3. `review_service.get_review()` returns the latest decision and all review audit entries.
4. The dashboard displays survey status, respondent and group roster, current notes, and review history.
5. The dashboard links to the survey detail and its call history.
6. Structured answers, discrepancies, and clarification records are marked unavailable because their upstream data models are not present on this branch.

### Save a Review Decision or Note

- **API:** `PATCH /api/reviews/{survey_id}`

1. The reviewer selects `Mark reviewed`, `Needs verification`, or `Save note`.
2. `reviewService.update()` sends the selected status and current note text.
3. `review_service.update_review()` reads the latest review event to preserve fields not changed by this update.
4. The service inserts a new `ReviewAuditEntry`; it does not change survey or respondent records.
5. The API returns the latest review state and complete audit history.
6. The dashboard refreshes the summary, detail, and visible history.

### Database Migration

- **File:** `backend/migrations/versions/0005_review_audit.py`

1. The backend container runs `alembic upgrade head` before starting FastAPI.
2. Alembic creates the review status enum and `review_audit_entries` table.
3. Each audit entry references its survey and stores a status, notes, and timestamp.
