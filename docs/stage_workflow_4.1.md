# Stage 4.1 Survey Review Dashboard

## Browse surveys

1. Open Review in the navigation.
2. `ReviewDashboard` calls `GET /api/reviews` with the selected status, search and page.
3. The service aggregates survey completion, record decisions, discrepancies and unresolved clarifications.
4. Select a survey to open its consolidated review.

## Inspect evidence

1. `ReviewSurvey` calls `GET /api/reviews/{survey_id}`.
2. The service loads paginated call records and audit entries.
3. The page displays comparison evidence and clarification history.
4. Expand a respondent record to inspect structured responses, correction history and session transcript messages.
5. Use the record and audit controls to navigate their pages.

## Record a decision

1. Choose a survey or record status and optionally enter a reviewer name and note.
2. `ReviewDecisionForm` sends `PATCH /api/reviews/{survey_id}`, including the call ID for a record decision.
3. The service locks the survey, reads the previous decision and appends an audit entry.
4. The dashboard reloads the decision and audit history.
5. Review actions leave original responses and corrections unchanged.

## Storage and configuration

1. Migration `0011_review_audits` adds the review audit table and status enum.
2. The latest audit entry determines each survey or record decision.
3. Mock response mode uses the local review fixture and keeps decisions in memory for the current page session.
4. The live API contract is in `docs/api-contracts/stage-4.1.md`.
