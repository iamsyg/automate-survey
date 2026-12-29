# API Contract — Stage 3.3: Clarification and Browser Follow-Up

## Create and inspect

| Method | Path | Body |
| --- | --- | --- |
| POST | `/api/reconciliation/{result_id}/clarifications` | `{"respondent_id": 2}` |
| GET | `/api/surveys/{survey_id}/clarifications` | Query parameters below |
| GET | `/api/clarifications/{id}` | None |
| POST | `/api/clarifications/{id}/schedule` | `{"scheduled_at": "2026-12-30T10:00:00Z"}` |
| POST | `/api/clarifications/{id}/cancel` | None |
| POST | `/api/clarifications/{id}/resolve` | `{"note": "Reviewed with respondent"}` |

List filters are `status`, `reconciliation_id`, `respondent_id`, `page` and `page_size`. The list returns `items`, `total`, `page`, `page_size` and `pages`. Create returns 201. Other successful operations return 200. Errors use `{"error": "string"}`, with 404 for missing records, 409 for invalid transitions or duplicates, and 422 for invalid input.

## Response shape

```json
{
  "id": 1,
  "survey_id": 1,
  "reconciliation_id": 4,
  "respondent_id": 2,
  "question_id": 3,
  "source_response_id": 7,
  "answer_response_id": null,
  "call_session_id": null,
  "prompt": "Please clarify your answer to this question: What is your age in years?",
  "status": "pending",
  "resolution_note": null,
  "created_at": "2026-12-28T10:00:00Z",
  "updated_at": "2026-12-28T10:00:00Z",
  "resolved_at": null,
  "scheduled_at": null,
  "invite_token": null
}
```

When scheduled, `scheduled_at`, `call_session_id` and `invite_token` identify the follow-up. Share `/respond/{invite_token}` with the selected respondent. The browser session asks only the clarification question.

## States

1. `pending` means a request exists and can be scheduled, cancelled or resolved with a reviewer note.
2. `scheduled` means a browser session is linked. A scheduled or available session can be cancelled. An active session cannot be cancelled through this endpoint.
3. `completed` means a follow-up answer was captured and the request still needs review. An answer may be unconfirmed.
4. `resolved` means the comparison became consistent after a confirmed follow-up or a reviewer recorded a resolution note. Manual resolution preserves the calculated reconciliation status and original responses.
5. `cancelled` means the request was cancelled or the follow-up ended without an answer. A new request can then be created.

Only respondents in the reconciliation result can be selected. Each result and respondent can have one active request at a time. The source response may be null for a missing answer. Follow-up answers are stored as new responses and linked through `answer_response_id`.
