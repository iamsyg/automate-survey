# API Contract — Stage 3.1: Structured Response Extraction

## Endpoints

### List responses for a survey
`GET /api/surveys/{survey_id}/responses`

Query params: `respondent_id`, `call_session_id`, `question_key`, `page`, `page_size`

Response:
```json
{
  "items": [
    {
      "id": 1,
      "survey_id": 1,
      "respondent_id": 2,
      "respondent_name": "Alice",
      "respondent_group_id": null,
      "call_session_id": 3,
      "question_id": 10,
      "question_key": "respondent_age",
      "question_text": "What is your age in years?",
      "response_type": "integer",
      "raw_transcript": "I am thirty two years old",
      "extracted_value": { "value": 32 },
      "confirmed_value": null,
      "confidence_score": 0.95,
      "source": "sarvam_llm",
      "status": "unconfirmed",
      "created_at": "2026-12-27T10:00:00Z",
      "updated_at": "2026-12-27T10:00:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20,
  "pages": 1
}
```

### Get single response
`GET /api/responses/{id}`

Response: same shape as a single item above, plus `corrections: []`

### Correct a response (reviewer action)
`PATCH /api/responses/{id}/correct`

Body:
```json
{ "corrected_value": { "value": 33 }, "note": "Respondent confirmed correct age" }
```

Response: updated response object with `confirmed_value` set.

## Status values
- `unconfirmed` — extracted but not yet confirmed
- `confirmed` — respondent confirmed the answer during the conversation
- `corrected` — a reviewer has applied a correction

## Error format
```json
{ "error": "string" }
```
