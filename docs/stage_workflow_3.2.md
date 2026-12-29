# Stage 3.2 — Response Reconciliation Backend Workflow

## Configure a comparison

1. The operator sends `POST /api/surveys/{survey_id}/reconciliation/rules` with a question ID and either a group ID or explicit respondent IDs.
2. `create_rule` checks that the question and participants belong to the survey.
3. The service stores the rule and calculates its first result. Duplicate scopes return `409`.
4. `GET /api/surveys/{survey_id}/reconciliation/rules` lists rules. The delete endpoint removes a rule and its result.

## Calculate a result

1. `recalculate` locks the configured rules for the survey or question.
2. The service resolves group members or the explicitly listed respondents by ID.
3. The service loads each respondent's latest response for the configured question.
4. Missing values produce `incomplete`. Unconfirmed answers produce `human_review`.
5. Confirmed and corrected values produce `consistent` when they agree or `needs_clarification` when they differ.
6. The service stores the explanation, compared values and links to the source responses.

## Refresh and display results

1. Capturing, confirming or correcting an answer recalculates the affected question's rules.
2. Changes to group membership and respondent records recalculate the survey's rules.
3. `POST /api/surveys/{survey_id}/reconciliation/recalculate` refreshes all configured results.
4. The frontend uses `GET /api/surveys/{survey_id}/reconciliation` with status, group and pagination filters.
5. `GET /api/reconciliation/{id}` returns one result and its source response IDs.

## Storage and verification

1. Migration `0009_response_reconciliation` adds rules, results and source links.
2. Example payloads are in `docs/fixtures/stage-3.2-reconciliation.json`.
3. The migration was applied to the local Docker database. Full backend suite verification remains pending.
