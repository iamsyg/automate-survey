# Stage 3.3 — Clarification Backend Workflow

## Create a request

1. The reviewer sends `POST /api/reconciliation/{result_id}/clarifications` with a respondent ID.
2. The service checks the result, selects the respondent's source response and builds a prompt from the question.
3. The service stores a pending request. A unique active key prevents duplicate requests for the same result and respondent.
4. The reviewer can list requests for a survey or retrieve one request by ID.

## Schedule a browser follow-up

1. The reviewer sends a future, timezone-aware `scheduled_at` to `POST /api/clarifications/{id}/schedule`.
2. The service creates a follow-up through `call_service.create_call` and links it to the request in the same transaction.
3. The response includes the invitation token and scheduled time.
4. The existing browser invitation flow makes the session available at the scheduled time.
5. The voice session asks the targeted question and ends after the respondent confirms the answer.

## Link and resolve the answer

1. The voice service stores the follow-up as a new structured response and links it to the clarification.
2. Reconciliation recalculates using the latest response for the respondent and question.
3. A confirmed answer that makes the comparison consistent resolves the request. Other completed requests remain available for review.
4. The reviewer can resolve a pending or completed request with a note, or cancel a request when its session is not active.
5. A session that ends without an answer cancels the request. Original responses remain available.

## Storage and documentation

1. Migration `0010_clarification_requests` creates the request table and links to results, responses and calls.
2. The migration was applied to the local Docker database.
3. API shapes and example payloads are in `docs/api-contracts/stage-3.3.md` and `docs/fixtures/stage-3.3-clarification.json`.

## Frontend review workflow

1. Open a survey's Reconciliation tab and expand a comparison in `ReconciliationCard`.
2. `ClarificationPanel` loads requests for that result through `clarificationService`.
3. Select an eligible respondent and create a clarification. The panel displays the generated prompt and status.
4. Schedule a pending request using local date and time. The service sends a timezone-aware timestamp.
5. Copy the invitation link and share it with the selected respondent. The existing `/respond/:token` page opens the browser session.
6. Refresh clarifications to see follow-up status and linked response IDs. Refresh results to reload the comparison.
7. Cancel an open request or resolve a pending or completed request with a reviewer note. The API validates each transition.
8. Mock response mode displays the reconciliation fixture. Clarification actions require the live API.
