# Stage 1.2 — Implementation Workflow

## Feature: Survey Management

---

### Create Survey

**API:** `POST /api/surveys`

1. Frontend `SurveyCreate` page collects name, description, type, status, and language via `SurveyForm`.
2. On submit, `surveyService.create()` sends a POST request using Axios.
3. FastAPI receives and validates the request body via `SurveyCreate` Pydantic schema.
4. `survey_service.create_survey()` creates a `Survey` SQLAlchemy model instance.
5. Session commits the record; PostgreSQL stores it in the `surveys` table.
6. Backend returns the created survey as `SurveyResponse`.
7. Frontend navigates to `/surveys/{id}` (SurveyDetail page).

---

### List Surveys

**API:** `GET /api/surveys?page=1&page_size=20&search=`

1. `SurveyList` page calls `surveyService.list()` on mount.
2. FastAPI receives page, page_size, and optional search query params.
3. `survey_service.get_surveys()` builds a SQLAlchemy SELECT with optional `ilike` filter on name and description.
4. Executes a count query for pagination metadata.
5. Fetches the page of results ordered by `created_at` descending.
6. Returns `SurveyListResponse` with items, total, page, page_size, pages.
7. Frontend renders the table with name, type, status badge, and creation date.
8. Pagination controls update the page state and re-fetch.

---

### Get Survey

**API:** `GET /api/surveys/{id}`

1. `SurveyDetail` or `SurveyEdit` page calls `surveyService.get(id)` on mount.
2. FastAPI routes to `get_survey` handler.
3. `survey_service.get_survey()` calls `db.get(Survey, id)`.
4. Returns 404 JSON error if not found.
5. Returns `SurveyResponse` on success.
6. Frontend renders the detail view or pre-fills the edit form.

---

### Update Survey

**API:** `PATCH /api/surveys/{id}`

1. `SurveyEdit` page pre-fills `SurveyForm` with existing survey data.
2. User edits fields and submits.
3. `surveyService.update()` sends a PATCH with only changed fields.
4. `survey_service.update_survey()` calls `get_survey()` to verify existence.
5. Iterates `model_dump(exclude_unset=True)` and applies each field via `setattr`.
6. Commits and refreshes the record.
7. Frontend navigates to `/surveys/{id}`.

---

### Delete Survey

**API:** `DELETE /api/surveys/{id}`

1. User clicks Delete on `SurveyList` or `SurveyDetail` and confirms the prompt.
2. `surveyService.delete()` sends a DELETE request.
3. `survey_service.delete_survey()` calls `get_survey()` to verify existence then `db.delete()`.
4. Returns HTTP 204 No Content.
5. Frontend removes the survey from the list or navigates back to `/surveys`.

---

### Database Migration

**File:** `migrations/versions/0001_create_surveys_table.py`

1. `alembic upgrade head` runs `upgrade()`.
2. Creates the `surveys` table with all columns.
3. Creates `surveytype` and `surveystatus` Postgres enums.
4. Creates an index on `surveys.id`.
5. `downgrade()` drops the table and both enum types.
