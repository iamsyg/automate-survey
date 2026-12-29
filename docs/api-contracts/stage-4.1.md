# Stage 4.1 Survey Review API

## Endpoints

1. `GET /api/reviews` lists survey summaries. Optional parameters are `status`, `search`, `page` and `page_size` (1–100, default 20).
2. `GET /api/reviews/{survey_id}` returns a summary, call records, outstanding discrepancies, clarification history and the review audit page. Parameters are `page`, `page_size` (1–50, default 10), `audit_page` and `audit_page_size` (1–100, default 20).
3. `PATCH /api/reviews/{survey_id}` appends a decision and returns the new audit entry.

## Decision payload

```json
{
  "status": "needs_verification",
  "note": "Confirm the age with the respondent.",
  "reviewer": "Reviewer A",
  "call_session_id": 2
}
```

1. Status is `pending`, `reviewed` or `needs_verification`. All transitions are permitted.
2. Omit `call_session_id` or set it to null for a survey decision. A supplied ID must belong to the survey. A record represents one call session, including follow-ups.
3. Note and reviewer are optional, with limits of 2,000 and 255 characters. A decision with the same status records a new audit entry and can add a note.
4. Each audit includes `id`, `survey_id`, `call_session_id`, `previous_status`, `status`, `note`, `reviewer` and `created_at`. The reviewer name is supplied by the operator and is not authenticated.
5. A new scope defaults to pending. `decided_at` identifies its latest decision and `reviewed_at` is populated when that decision is reviewed.
6. Unknown surveys or records return 404. Invalid input returns 422 using the existing error format.

## Response shapes

1. Lists use `items`, `total`, `page`, `page_size` and `pages`.
2. A summary includes `survey_id`, `survey_name`, `survey_status`, the latest survey decision fields, and counts for respondents, records, completed records, responses, pending/reviewed/verification records, discrepancies and unresolved clarifications.
3. Detail contains `summary`, `records`, `discrepancies`, `clarifications` and `audit`. Records and audit are independently paginated.
4. Each record includes its call ID, respondent, call type and status, scheduled time, decision fields, structured responses with correction history, and ordered transcript messages.
5. Discrepancies use the Stage 3.2 comparison shape. Clarifications include respondent, comparison, source and answer response IDs, follow-up call ID, prompt, status and resolution note.
6. Counts include all call sessions. Completed records count sessions with completed status. Outstanding discrepancies include non-consistent comparisons. Unresolved clarifications include pending, scheduled and completed requests.
7. Review decisions only append audit entries. Original responses and corrections remain unchanged. Example payloads are in `docs/fixtures/stage-4.1-review.json`.
