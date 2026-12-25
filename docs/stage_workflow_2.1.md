# Stage 2.1 — Implementation Workflow

## Feature: Survey Questionnaire Management

### Create Survey with Default Questionnaire

- **API:** `POST /api/surveys`

1. The frontend submits survey details to the surveys API.
2. FastAPI validates the request with `SurveyCreate`.
3. `survey_service.create_survey()` adds the survey and flushes it to get its ID.
4. `add_default_questionnaire()` adds the fixed demo questionnaire and its questions.
5. The service commits the survey and questionnaire records together.
6. The API returns the created survey.

### Fetch a Survey Questionnaire

- **API:** `GET /api/surveys/{survey_id}/questionnaire`

1. `QuestionnairePreview` requests the questionnaire for the survey ID.
2. FastAPI routes the request to `questionnaire_service.get_survey_questionnaire()`.
3. The service checks that the survey exists and loads its first questionnaire with ordered questions.
4. `QuestionnaireResponse` validates the response and each question's configuration.
5. The API returns the questionnaire and question list.
6. The page groups questions by survey-level and respondent-level applicability.
7. The page displays question order, response type, required state, and validation rules.

### Fetch a Questionnaire by ID

- **API:** `GET /api/questionnaires/{questionnaire_id}`

1. A client requests a questionnaire by ID.
2. FastAPI routes the request to `questionnaire_service.get_questionnaire()`.
3. The service loads the questionnaire and its ordered questions.
4. The API validates and returns the questionnaire response.

### Database Migration

- **File:** `backend/migrations/versions/0003_questionnaire_tables.py`

1. The backend container runs `alembic upgrade head` before starting FastAPI.
2. Alembic creates questionnaire and question tables, enums, indexes, and constraints.
3. Alembic attaches the fixed demo questionnaire to surveys that already exist.
4. New surveys receive a default questionnaire through `create_survey()`.
