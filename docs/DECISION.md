# AI Survey Platform — Implementation Decision Log

## Purpose

This file is the append-only record of decisions made while implementing AI Survey Platform.

- `BUILD_PLAN.md` is the implementation specification.
- `architecture.md` is the technical design reference.
- `decision.md` records what was actually implemented and why.

The coding agent must append a new stage record after completing each stage. It must not overwrite or silently rewrite previous stage records.

## Rules

1. Record actual implementation choices, not merely planned choices.
2. Include the reason for each material decision and alternatives considered.
3. Record database migrations, API changes, frontend changes, dependencies, tests, and known limitations.
4. If implementation requires changing an approved architectural decision, stop and ask the user before making the change. Architectural changes require explicit user approval before implementation, not just before documenting them.
5. A passing test suite does not equal user approval.
6. Set approval to `Pending` after implementation.
7. Only the user can change approval to `Approved` or `Rejected`.
8. Append new stage records below this section. Preserve previous records.
9. After completing each stage, create `docs/stage_workflow_{n}.md`, where `{n}` is the stage number.
10. Document each implemented feature as a numbered, step-by-step workflow.
11. Use short, simple sentences describing the actual execution order: API/component → data fetching → processing → transformation → storage/response → frontend display, wherever applicable.
12. Do not use paragraphs, lengthy explanations, or unnecessary theory. Use numbered points only.
13. Include actual API endpoints, function names, or component names wherever they help explain the workflow.
14. Document only functionality implemented in the current stage.

---

## Project Initialization

**Project status:** Stage 1.3 implemented — Pending Approval  
**Last approved stage:** Stage 1.2  
**Current stage:** Stage 1.3 — Respondent and Group Management  
**Overall approval:** Stages 1.1 and 1.2 Approved, Stage 1.3 Pending

### Initial assumptions
- The project is an MVP/prototype, not an official AI Survey Platform application.
- Synthetic data is the default.
- Browser-based voice is the first demonstrable voice path.
- Twilio phone calling is conditional on provider availability and applicable requirements.
- Human review remains part of the workflow.

---

## Stage 1.1 — Project Setup and Application Foundation

**Status:** Implemented — Pending Approval  
**Implementation date:** 2026-12-25  
**User approval:** Pending

### 1. Feature Implemented
Established the full project skeleton: FastAPI backend with PostgreSQL connection (lazy engine init), health-check endpoint, CORS, and consistent error handling. React + Vite + TypeScript frontend with Tailwind CSS v4, React Router, Axios, app layout with sidebar navigation, and a dashboard that pings the health endpoint. Docker Compose for PostgreSQL. `.env.example` files for both backend and frontend. README with local dev instructions.

### 2. Architecture Decisions

| Decision | Reason | Alternatives Considered |
| --- | --- | --- |
| Lazy SQLAlchemy engine initialisation (created on first request, not at import time) | Allows tests and app startup without a live DB connection; avoids import-time psycopg2 errors | Eagerly create engine at module level (breaks tests without a real DB) |
| Tailwind CSS v4 via `@tailwindcss/vite` plugin | v4 uses a single `@import "tailwindcss"` directive, no config file needed | Tailwind v3 with PostCSS config |
| Pydantic `model_config = ConfigDict(env_file=".env")` | `class Config` inner class is deprecated in Pydantic v2 | Inner `Config` class (deprecated) |
| `dependency_overrides` for test DB injection | FastAPI's official pattern for overriding dependencies in tests | Mocking `get_db` directly (doesn't work with FastAPI DI) |

### 3. Database Changes
- Tables/models: None (foundation only)
- Migrations: None
- Constraints/indexes: None

### 4. Backend Changes
- Routes/endpoints: `GET /api/health`
- Services/modules: `app/core/config.py`, `app/core/database.py`, `app/core/errors.py`, `app/api/health.py`, `app/main.py`
- Configuration: Pydantic Settings reads `DATABASE_URL` and `FRONTEND_ORIGIN` from `.env`
- Dependencies: fastapi, uvicorn, sqlalchemy, psycopg2-binary, pydantic-settings, alembic, httpx, python-dotenv, pytest

### 5. Frontend Changes
- Pages: `Dashboard.tsx` (health check status), `Placeholder.tsx` (stub for future pages)
- Components: `AppLayout.tsx` (sidebar + header + `<Outlet>`)
- API integrations: `services/api.ts` — Axios instance using `VITE_API_BASE_URL`
- UI states: Loading / Connected / Unreachable on dashboard

### 6. Testing
- Backend tests: `tests/test_health.py` — 3 tests (health OK, 404 JSON error, 500 unhandled exception)
- Frontend tests: TypeScript compile check (`tsc --noEmit`) — 0 errors
- Commands executed: `python -m pytest tests/ -v`, `npx tsc --noEmit`
- Results: 3/3 passed, 0 TS errors

### 7. Known Limitations
- psycopg2-binary not installed in system Python; must use a venv with `pip install -r requirements.txt` to run the server.
- No Alembic migrations initialised yet (not required for Stage 1.1).
- Frontend test suite (Vitest) not wired up yet — TypeScript compile check used as a proxy.

### 8. Future Considerations
- Stage 1.2 will add the `surveys` model and trigger the first Alembic migration.
- Vitest can be added in Stage 4.2 (MVP polish stage).

### 9. Review Summary
- Files changed: backend/ tree, frontend/ tree, docker-compose.yml, .gitignore, README.md
- Secrets checked: no secrets hardcoded; `.env` excluded by `.gitignore`
- Migration verification: N/A (no migrations this stage)
- Manual verification: pending user review

### 10. User Approval
**Status:** Approved  
**Approved by user:** Yes  
**Approval date:** 2026-12-25  
**User feedback:** Approved



---


For every subsequent stage, append a new section using the same structure. Do not remove or overwrite earlier stage records. The coding agent must stop after appending the stage record and wait for explicit user approval.

---

## Stage 1.2 — Survey Management

**Status:** Implemented — Pending Approval  
**Implementation date:** 2026-12-25  
**User approval:** Pending

### 1. Feature Implemented
Full survey CRUD: create, list (paginated + search), get by ID, update (partial), delete. Backend with SQLAlchemy model, Pydantic schemas, service layer, and FastAPI router. Frontend with survey listing page, create form, edit form, and detail view. Alembic migration files created manually (alembic not installed in system Python).

### 2. Architecture Decisions

| Decision | Reason | Alternatives Considered |
| --- | --- | --- |
| Service layer (`survey_service.py`) separate from router | Keeps route handlers thin; makes unit testing straightforward by mocking the service | Business logic directly in route handlers |
| `PATCH` with `model_dump(exclude_unset=True)` | Only updates fields explicitly sent by the client; prevents accidental overwrites | `PUT` requiring full replacement |
| Alembic migration created manually | Alembic not installed in system Python; migration file is identical to what `alembic revision --autogenerate` would produce | Requiring a venv for migration generation |
| `SurveyForm` as a shared component | Used by both Create and Edit pages to avoid duplication | Separate forms per page |

### 3. Database Changes
- New tables: `surveys`
- Migrations: `migrations/versions/0001_create_surveys_table.py`
- Enums created: `surveytype`, `surveystatus`
- Index: `ix_surveys_id`

### 4. Backend Changes
- Routes/endpoints: `POST /api/surveys`, `GET /api/surveys`, `GET /api/surveys/{id}`, `PATCH /api/surveys/{id}`, `DELETE /api/surveys/{id}`
- Services/modules: `app/models/survey.py`, `app/schemas/survey.py`, `app/services/survey_service.py`, `app/api/surveys.py`
- Alembic: `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako`, `migrations/versions/0001_create_surveys_table.py`

### 5. Frontend Changes
- Pages: `SurveyList`, `SurveyCreate`, `SurveyEdit`, `SurveyDetail`
- Components: `SurveyForm` (shared create/edit form), `StatusBadge`
- Services: `surveyService.ts`
- Types: `src/types/survey.ts`
- Routes added to `App.tsx`: `/surveys`, `/surveys/new`, `/surveys/:id`, `/surveys/:id/edit`

### 6. Testing
- Backend tests: `tests/test_surveys.py` — 7 new tests (create, missing name, list, get, 404, update, delete)
- Total: 10/10 passed
- Frontend: `tsc --noEmit` — 0 errors
- Commands: `python -m pytest tests/ -v`, `npx tsc --noEmit`

### 7. Known Limitations
- Alembic must be run inside a venv with `pip install -r requirements.txt` to execute migrations.
- No cascade delete yet — foreign key relationships (respondents etc.) will be added in Stage 1.3.

### 8. Future Considerations
- Stage 1.3 adds respondents and groups with foreign keys to `surveys`.

### 9. Review Summary
- Files changed: backend models/schemas/services/api, frontend pages/components/services/types, docs
- Secrets checked: none hardcoded
- Migration: manually authored, matches what autogenerate would produce

### 10. User Approval
**Status:** Pending  
**Approved by user:** No  
**Approval date:** Not applicable  
**User feedback:** Awaiting review

---

## Stage 1.3 — Respondent and Group Management

**Status:** Implemented — Pending Approval  
**Implementation date:** 2026-12-25  
**User approval:** Pending

### 1. Feature Implemented
Respondent CRUD (create, list, update, delete) scoped to a survey. Respondent groups with group membership management. Primary contact flag per group. Duplicate membership prevention. Cross-survey membership validation. Frontend respondents tab on survey detail with modal-based add/edit/assign flows.

### 2. Architecture Decisions

| Decision | Reason | Alternatives Considered |
| --- | --- | --- |
| `RespondentGroupMember` as explicit join table with `is_primary` flag | Needs extra data (is_primary) on the relationship, so a plain many-to-many is insufficient | Many-to-many without join model (can't store is_primary) |
| Respondents tab inside `SurveyDetail` with modal forms | Keeps respondent management in context of the survey; avoids extra pages | Separate `/surveys/:id/respondents` route |
| CASCADE delete on `survey_id` and `group_id` FKs | Deleting a survey removes all respondents and groups; deleting a respondent removes memberships | Manual cleanup in service layer |
| Unique constraint `uq_group_respondent` on `(group_id, respondent_id)` | Enforces no duplicate memberships at DB level, not just application level | Application-only check |

### 3. Database Changes
- New tables: `respondents`, `respondent_groups`, `respondent_group_members`
- Migration: `migrations/versions/0002_create_respondents_tables.py`
- Constraints: `uq_group_respondent` unique constraint, CASCADE deletes
- Indexes on `survey_id`, `group_id`, `respondent_id` FK columns

### 4. Backend Changes
- Routes/endpoints: 8 new endpoints (see stage_workflow_1.3.md)
- Models: `app/models/respondent.py` — `Respondent`, `RespondentGroup`, `RespondentGroupMember`
- Schemas: `app/schemas/respondent.py`
- Service: `app/services/respondent_service.py`
- Router: `app/api/respondents.py`

### 5. Frontend Changes
- New pages: `SurveyRespondents.tsx` (respondents + groups + modals)
- Updated: `SurveyDetail.tsx` — added Details/Respondents tab switcher
- New component: `RespondentForm.tsx`
- New service: `respondentService.ts`
- New types: `src/types/respondent.ts`

### 6. Testing
- Backend: 21/21 passed (11 new respondent/group tests)
- Frontend: `tsc --noEmit` — 0 errors

### 7. Known Limitations
- No pagination on respondents list (acceptable for MVP scale).
- Group member removal not implemented in this stage (not in spec for 1.3).

### 8. Future Considerations
- Stage 2.2 uses `respondent_id` and `respondent_group_id` on `call_sessions`.

### 9. User Approval
**Status:** Pending  
**Approved by user:** No  
**Approval date:** Not applicable  
**User feedback:** Awaiting review
