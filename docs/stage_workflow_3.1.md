# Stage 3.1 — Structured Response Extraction Backend Workflow

## Capture and Confirm an Answer

1. The voice API receives respondent text or transcribes respondent audio through Sarvam STT.
2. `voice_service.process_turn` reads the active questionnaire question while the session is in `ANSWER_CAPTURE`.
3. The service stores the respondent transcript in `conversation_messages` with that question's `question_key`.
4. `save_answer` extracts and stores the answer as `unconfirmed`, so ending the session does not discard an answer that has not yet been verbally confirmed.
5. The voice state machine asks the respondent to confirm the answer.
6. When the respondent confirms, `save_confirmed_answer` changes the row to `confirmed` and uses the stored extraction.

## Extract and Store the Structured Value

1. `response_service._extract` sends the question key, question text, response type, validation rules and transcript to Sarvam 105B when the respondent answer is captured.
2. The service parses the JSON result and validates the value against the configured response type and rules.
3. If Sarvam is unavailable or its result is invalid, deterministic fallback parsing runs. Invalid fallback values are stored as null.
4. `SurveyResponse` stores survey, respondent or group, call session, question, transcript, extracted value, confirmation, confidence, source and status. An unconfirmed captured answer is visible before the conversation ends.
5. A unique call-session/question constraint prevents duplicate response rows.

## List and Read Responses

1. The frontend calls `GET /api/surveys/{survey_id}/responses` with optional respondent, call-session and question-key filters.
2. The API validates the survey and applies page and page-size bounds.
3. `response_service.list_responses` returns response records with question and respondent labels.
4. `GET /api/responses/{response_id}` returns one response and its correction history.

## Correct a Response

1. A reviewer sends `PATCH /api/responses/{response_id}/correct` with `corrected_value` and an optional note.
2. The service validates the corrected value against the configured question type and validation rules.
3. The service appends a `ResponseCorrection` with the previous value and correction details.
4. The service updates `confirmed_value` and sets the response status to `corrected`.
5. The original extracted value and transcript remain available.

## Migration and Verification

1. Alembic revision `0008_structured_responses` creates the response tables and enum.
2. Python compilation passed. Automated tests and live database migration were not run for this implementation.
