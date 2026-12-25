# Stage 1.3 — Implementation Workflow

## Feature: Respondent and Group Management

---

### Create Respondent

**API:** `POST /api/surveys/{survey_id}/respondents`

1. User clicks "+ Add Respondent" on the survey Respondents tab.
2. Modal opens with `RespondentForm`.
3. On submit, `respondentService.create()` sends a POST request.
4. FastAPI validates the body via `RespondentCreate` schema.
5. `respondent_service.create_respondent()` verifies the survey exists, then inserts a `Respondent` record.
6. Returns `RespondentResponse` with HTTP 201.
7. Frontend closes the modal and reloads the respondents list.

---

### List Respondents

**API:** `GET /api/surveys/{survey_id}/respondents`

1. `SurveyRespondents` component calls `respondentService.list()` on mount.
2. `respondent_service.list_respondents()` verifies the survey, then queries all respondents ordered by `created_at`.
3. Returns list of `RespondentResponse`.
4. Frontend renders a table with name, phone, language, and status.

---

### Update Respondent

**API:** `PATCH /api/respondents/{id}`

1. User clicks Edit on a respondent row.
2. Modal opens with `RespondentForm` pre-filled.
3. `respondentService.update()` sends PATCH with changed fields only.
4. `respondent_service.update_respondent()` applies `model_dump(exclude_unset=True)` to the existing record.
5. Returns updated `RespondentResponse`.

---

### Delete Respondent

**API:** `DELETE /api/respondents/{id}`

1. User clicks Delete and confirms the prompt.
2. `respondentService.delete()` sends DELETE.
3. Backend removes the respondent; CASCADE removes group memberships.
4. Returns HTTP 204.

---

### Create Group

**API:** `POST /api/surveys/{survey_id}/groups`

1. User clicks "+ New Group".
2. Modal opens with group name and description fields.
3. `respondentService.createGroup()` sends POST.
4. `respondent_service.create_group()` verifies survey, inserts `RespondentGroup`.
5. Returns `GroupResponse` with HTTP 201.

---

### List Groups

**API:** `GET /api/surveys/{survey_id}/groups`

1. `SurveyRespondents` loads groups alongside respondents on mount.
2. `respondent_service.list_groups()` returns all groups with their members.
3. Frontend renders each group as a card showing name, description, and member list.

---

### Assign Respondent to Group

**API:** `POST /api/groups/{group_id}/respondents`

1. User clicks "+ Assign Respondent" on a group card.
2. Modal shows a dropdown of survey respondents and a primary contact checkbox.
3. `respondentService.addMember()` sends POST with `respondent_id` and `is_primary`.
4. `respondent_service.add_member_to_group()` validates:
   - Respondent and group belong to the same survey.
   - Respondent is not already a member (returns 409 if duplicate).
   - If `is_primary`, clears existing primary flag on other members.
5. Inserts `RespondentGroupMember` record.
6. Returns updated `GroupResponse`.
7. Frontend closes modal and reloads.

---

### List Group Members

**API:** `GET /api/groups/{group_id}/respondents`

1. Returns `GroupResponse` including nested `members` with full respondent details.
2. Frontend displays each member with a "Primary" badge if applicable.

---

### Database Migrations

**Files:** `migrations/versions/0001_create_surveys_table.py`, `migrations/versions/0002_create_respondents_and_groups.py`

1. Docker Compose waits for PostgreSQL to pass its health check.
2. The backend container runs `alembic upgrade head` before starting Uvicorn.
3. Alembic applies the surveys migration, then the respondents and groups migration.
4. The API starts after both revisions are applied successfully.
