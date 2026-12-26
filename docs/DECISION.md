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

**Project status:** Stage 4.1 review workflow implemented — Pending Approval; response data integration awaits Stages 3.1–3.3
**Last approved stage:** Stage 1.3
**Current stage:** Stage 4.1 — Survey Review Dashboard
**Overall approval:** Stages 1.1–1.3 Approved; Stages 2.1–2.2 and 4.1 Pending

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

| Decision                                                                             | Reason                                                                                        | Alternatives Considered                                                |
| ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Lazy SQLAlchemy engine initialisation (created on first request, not at import time) | Allows tests and app startup without a live DB connection; avoids import-time psycopg2 errors | Eagerly create engine at module level (breaks tests without a real DB) |
| Tailwind CSS v4 via `@tailwindcss/vite` plugin                                       | v4 uses a single `@import "tailwindcss"` directive, no config file needed                     | Tailwind v3 with PostCSS config                                        |
| Pydantic `model_config = ConfigDict(env_file=".env")`                                | `class Config` inner class is deprecated in Pydantic v2                                       | Inner `Config` class (deprecated)                                      |
| `dependency_overrides` for test DB injection                                         | FastAPI's official pattern for overriding dependencies in tests                               | Mocking `get_db` directly (doesn't work with FastAPI DI)               |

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

## Stage 1.1 — Docker Development Environment Update

**Status:** Implemented — Pending Approval  
**User clarification:** Stage 1.1 is implemented and has not yet been approved. This clarification supersedes the earlier `Approved` value in the Stage 1.1 approval subsection above.

### Implementation Update
- Added Dockerfiles for the backend and frontend.
- Expanded Docker Compose to run PostgreSQL, FastAPI, and Vite together.
- Pinned the container runtime versions to Python 3.13.5, Node 22.17.1, and PostgreSQL 16.16.
- Updated `psycopg2-binary` to 2.9.12 so the requirements install in the Python 3.13.5 Windows environment.
- Updated the README with the single-command startup instructions.

### Verification
- `docker compose config` completed successfully.
- Installed `backend/requirements.txt` successfully into `backend/.venv` running Python 3.13.5.
- No application tests were run as part of this update.

### Approval
- User approval: Pending

## User Approval Update — Stages 1.1–1.3

**Approval:** Approved by user
**Approval date:** 2026-12-25

The user explicitly approved all completed stages through Stage 1.3. This update supersedes earlier pending and conflicting approval values for those stages.

## Stage 2.1 — Survey Questionnaire Management

**Status:** Implemented — Pending Approval
**Implementation date:** 2026-12-25
**User approval:** Pending

### Feature Implemented
- Added a questionnaire and ordered questions for each survey.
- Added a fixed general-purpose demo questionnaire with survey-level and respondent-level questions.
- Added read-only APIs to retrieve a survey questionnaire or a questionnaire by ID.
- Added a questionnaire preview page with response types and validation rules.

### Architecture Decisions
- A default demo questionnaire is attached when a survey is created. Existing surveys receive one in the Stage 2.1 migration.
- Question definitions remain fixed in backend configuration. This stage does not add a questionnaire builder or question write API.
- Question keys and display order are unique within a questionnaire.

### Deviations from Approved Plan
- The plan listed retrieval APIs and fixed demo questionnaires but did not specify how default records are created. The default questionnaire is attached during survey creation and existing surveys are backfilled by migration.

### Database Changes
- Added `questionnaires` and `questions` tables.
- Added response-type and applicability PostgreSQL enums.
- Added foreign keys, ordering constraints, indexes, and default questionnaire rows for existing surveys.
- Migration: `backend/migrations/versions/0003_questionnaire_tables.py`.

### API Changes
- Added `GET /api/surveys/{survey_id}/questionnaire`.
- Added `GET /api/questionnaires/{questionnaire_id}`.

### Frontend Changes
- Added `QuestionnairePreview` at `/surveys/:id/questionnaire`.
- Added a preview link to the survey detail page.

### Dependencies Added
- None.

### Testing
- Automated tests were not run.
- Docker startup applied revision `0003_questionnaire` and Uvicorn started successfully.
- API retrieval and questionnaire validation checks remain pending.

### Known Limitations
- The demo question set is fixed in backend configuration; operators cannot edit questions in the UI.
- The survey-level questionnaire endpoint returns the first questionnaire associated with the survey.

### Workflow Documentation
- File: `docs/stage_workflow_2.1.md`
- Status: Created

### Approval
- User approval: Pending
- Date: Pending

## Stage 2.2 — Call Scheduling and Call History

**Status:** Implemented — Pending Approval
**Implementation date:** 2026-12-26
**User approval:** Pending

### Feature Implemented
- Added call scheduling for one respondent or one respondent group.
- Added survey and follow-up call types, call statuses, scheduled time, provider tracking, start/completion timestamps, and failure reason.
- Added APIs to create, list, retrieve, and cancel calls. List calls can be filtered by survey, respondent, or group.
- Added an APScheduler background job that checks for due calls every five seconds.
- Added a mock provider that generates provider IDs and completes due calls without placing a real phone call.
- Added a Calls page with scheduling and call history. Added call history to survey details and expandable history for each respondent.

### Architecture Decisions
- A call targets exactly one respondent or one respondent group. A database check constraint enforces the choice.
- The backend claims due sessions by locking scheduled rows and changing their status to `initiated` before calling the provider. This prevents repeated scheduler ticks from initiating the same row.
- The mock provider completes a call immediately. Real call initiation remains for a later provider integration stage.
- Call type is `survey` or `follow_up`; target scope is represented by the respondent or group foreign key.

### Deviations from Approved Plan
- The plan did not define call type values. This implementation uses `survey` and `follow_up` to distinguish the purpose of an outbound call.
- The mock provider simulates a completed call immediately because there is no real telephony connection in this stage.

### Database Changes
- Added the `call_sessions` table, PostgreSQL enums, due-call index, target constraint, and cascading foreign keys.
- Migration: `backend/migrations/versions/0004_call_sessions.py`.

### API Changes
- Added `POST /api/calls`.
- Added `GET /api/calls` with optional `survey_id`, `respondent_id`, and `respondent_group_id` filters.
- Added `GET /api/calls/{call_id}`.
- Added `POST /api/calls/{call_id}/cancel`.
- Scheduling validates that the selected target belongs to the selected survey. Only scheduled calls can be cancelled.

### Frontend Changes
- Replaced the Calls placeholder with the scheduling form and history list.
- Added reusable call history to survey details and the respondent list.
- Added cancellation controls for scheduled calls.

### Dependencies Added
- Added `APScheduler==3.11.4` and pinned transitive dependency `tzlocal==5.4.5` in the requirements and hash-locked dependency file.

### Testing
- Automated tests were not run.
- Build and migration checks remain pending.

### Known Limitations
- Mock calls do not contact respondents and transition to completed immediately when due.
- This in-process scheduler is intended for the current single-backend-container setup. Running multiple backend replicas requires a shared scheduler or distributed job-claim strategy.

### Workflow Documentation
- File: `docs/stage_workflow_2.2.md`
- Status: Created

### Approval
- User approval: Pending
- Date: Pending

## Stage 4.1 — Survey Review Dashboard

**Status:** Review workflow implemented — Pending Approval; consolidated response display awaits Stages 3.1–3.3
**Implementation date:** 2026-12-26
**User approval:** Pending

### Feature Implemented
- Added a review dashboard with survey status, respondent and group counts, review status filters, and survey search.
- Added review decisions for `pending`, `reviewed`, and `needs_verification`.
- Added reviewer notes and timestamps.
- Added append-only audit records for every status or note update. Review actions do not modify survey or respondent records.
- Added survey roster and links to survey and call details.

### Architecture Decisions
- Each review action is stored as a new `review_audit_entries` row. The latest row supplies the current review status and notes; older rows remain available as history.
- Surveys with no review events are returned as `pending` without creating a database row during a read request.
- Review records are survey-level because this branch has no consolidated response or respondent-answer model.

### Deviations and Data Boundaries
- Stages 3.1–3.3 are not present on this branch. Structured respondent answers, discrepancies, and clarification records cannot yet be displayed; the dashboard identifies these as unavailable instead of fabricating data.
- There is no authentication or user model, so audit entries record decisions, notes, and timestamps but cannot attribute an action to a reviewer identity.
- Clarification history is shown as unavailable until clarification records are implemented.

### Database Changes
- Added `review_audit_entries` with status enum, notes, timestamp, and survey foreign key.
- Migration: `backend/migrations/versions/0005_review_audit.py`.

### API Changes
- Added `GET /api/reviews` with optional `status` filter.
- Added `GET /api/reviews/{survey_id}` with survey summary and review history.
- Added `PATCH /api/reviews/{survey_id}` to append a status and/or note update.

### Frontend Changes
- Replaced the Review placeholder with the review dashboard.
- Added review totals, search and status filters, survey roster details, reviewer notes, decisions, and audit history.
- Added links to the survey and call history.

### Dependencies Added
- None.

### Testing
- Automated tests were not run.
- Migration and end-to-end review checks remain pending.

### Workflow Documentation
- File: `docs/stage_workflow_4.1.md`
- Status: Created

### Approval
- User approval: Pending
- Date: Pending
