# API Contract — Stage 3.2: Response Reconciliation

## Endpoints

### List reconciliation results for a survey
`GET /api/surveys/{survey_id}/reconciliation`

Query params: `status` (consistent|needs_clarification|incomplete|human_review), `respondent_group_id`, `page`, `page_size`

Response:
```json
{
  "items": [
    {
      "id": 1,
      "survey_id": 1,
      "respondent_group_id": 1,
      "respondent_group_name": "Household A",
      "question_id": 2,
      "question_key": "respondent_age",
      "question_text": "What is your age in years?",
      "status": "needs_clarification",
      "explanation": "Respondent A reported 32, Respondent B reported 35.",
      "compared_values": [
        {
          "respondent_id": 1,
          "respondent_name": "Alice",
          "response_id": 2,
          "value": 32
        },
        {
          "respondent_id": 2,
          "respondent_name": "Bob",
          "response_id": 5,
          "value": 35
        }
      ],
      "created_at": "2026-12-27T10:00:00Z",
      "updated_at": "2026-12-27T10:01:00Z"
    }
  ],
  "total": 3,
  "page": 1,
  "page_size": 20,
  "pages": 1
}
```

### Get single reconciliation result
`GET /api/reconciliation/{id}`

Response: same shape as a single item above.

### Recalculate reconciliation for a survey
`POST /api/surveys/{survey_id}/reconciliation/recalculate`

Response:
```json
{ "recalculated": 5 }
```

## Status values
- `consistent` — all compared responses agree
- `needs_clarification` — responses conflict
- `incomplete` — one or more responses are missing
- `human_review` — requires manual reviewer decision

## Compared value shape
```json
{
  "respondent_id": 1,
  "respondent_name": "Alice",
  "response_id": 2,
  "value": 32
}
```
`value` is `null` when the response is missing (incomplete case).

## Error format
```json
{ "error": "string" }
```
