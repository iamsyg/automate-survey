# AI Survey Platform — Implementation Decision Log\n\n## Purpose\n\nThis file is the append-only record of decisions made while implementing AI Survey Platform.\n\n- `BUILD_PLAN.md` is the implementation specification.\n- `architecture.md` is the technical design reference.\n- `decision.md` records what was actually implemented and why.\n\nThe coding agent must append a new stage record after completing each stage. It must not overwrite or silently rewrite previous stage records.\n\n## Rules\n\n1. Record actual implementation choices, not merely planned choices.\n2. Include the reason for each material decision and alternatives considered.\n3. Record database migrations, API changes, frontend changes, dependencies, tests, and known limitations.\n4. If implementation requires changing an approved architectural decision, stop and ask the user before making the change. Architectural changes require explicit user approval before implementation, not just before documenting them.\n5. A passing test suite does not equal user approval.\n6. Set approval to `Pending` after implementation.\n7. Only the user can change approval to `Approved` or `Rejected`.\n8. Append new stage records below this section. Preserve previous records.\n9. After completing each stage, create `docs/stage_workflow_{n}.md`, where `{n}` is the stage number.\n10. Document each implemented feature as a numbered, step-by-step workflow.\n11. Use short, simple sentences describing the actual execution order: API/component → data fetching → processing → transformation → storage/response → frontend display, wherever applicable.\n12. Do not use paragraphs, lengthy explanations, or unnecessary theory. Use numbered points only.\n13. Include actual API endpoints, function names, or component names wherever they help explain the workflow.\n14. Document only functionality implemented in the current stage.\n\n---\n\n## Project Initialization\n\n**Project status:** Stage 2.2 implemented — Pending Approval\n**Last approved stage:** Stage 1.3\n**Current stage:** Stage 2.2 — Call Scheduling and Call History\n**Overall approval:** Stages 1.1–1.3 Approved, Stages 2.1–2.2 Pending\n\n### Initial assumptions\n- The project is an MVP/prototype, not an official AI Survey Platform application.\n- Synthetic data is the default.\n- Browser-based voice is the first demonstrable voice path.\n- Twilio phone calling is conditional on provider availability and applicable requirements.\n- Human review remains part of the workflow.\n\n---\n\n## Stage 1.1 — Project Setup and Application Foundation\n\n**Status:** Implemented — Pending Approval\n**Implementation date:** 2026-12-25\n**User approval:** Pending\n\n### 1. Feature Implemented\nEstablished the full project skeleton: FastAPI backend with PostgreSQL connection (lazy engine init), health-check endpoint, CORS, and consistent error handling. React + Vite + TypeScript frontend with Tailwind CSS v4, React Router, Axios, app layout with sidebar navigation, and a dashboard that pings the health endpoint. Docker Compose for PostgreSQL. `.env.example` files for both backend and frontend. README with local dev instructions.\n\n### 2. Architecture Decisions\n\n| Decision                                                                             | Reason                                                                                        | Alternatives Considered                                                |\n| ------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |\n| Lazy SQLAlchemy engine initialisation (created on first request, not at import time) | Allows tests and app startup without a live DB connection; avoids import-time psycopg2 errors | Eagerly create engine at module level (breaks tests without a real DB) |\n| Tailwind CSS v4 via `@tailwindcss/vite` plugin                                       | v4 uses a single `@import "tailwindcss"` directive, no config file needed                     | Tailwind v3 with PostCSS config                                        |\n| Pydantic `model_config = ConfigDict(env_file=".env")`                                | `class Config` inner class is deprecated in Pydantic v2                                       | Inner `Config` class (deprecated)                                      |\n| `dependency_overrides` for test DB injection                                         | FastAPI's official pattern for overriding dependencies in tests                               | Mocking `get_db` directly (doesn't work with FastAPI DI)               |\n\n### 3. Database Changes\n- Tables/models: None (foundation only)\n- Migrations: None\n- Constraints/indexes: None\n\n### 4. Backend Changes\n- Routes/endpoints: `GET /api/health`\n- Services/modules: `app/core/config.py`, `app/core/database.py`, `app/core/errors.py`, `app/api/health.py`, `app/main.py`\n- Configuration: Pydantic Settings reads `DATABASE_URL` and `FRONTEND_ORIGIN` from `.env`\n- Dependencies: fastapi, uvicorn, sqlalchemy, psycopg2-binary, pydantic-settings, alembic, httpx, python-dotenv, pytest\n\n### 5. Frontend Changes\n- Pages: `Dashboard.tsx` (health check status), `Placeholder.tsx` (stub for future pages)\n- Components: `AppLayout.tsx` (sidebar + header + `<Outlet>`)\n- API integrations: `services/api.ts` — Axios instance using `VITE_API_BASE_URL`\n- UI states: Loading / Connected / Unreachable on dashboard\n\n### 6. Testing\n- Backend tests: `tests/test_health.py` — 3 tests (health OK, 404 JSON error, 500 unhandled exception)\n- Frontend tests: TypeScript compile check (`tsc --noEmit`) — 0 errors\n- Commands executed: `python -m pytest tests/ -v`, `npx tsc --noEmit`\n- Results: 3/3 passed, 0 TS errors\n\n### 7. Known Limitations\n- psycopg2-binary not installed in system Python; must use a venv with `pip install -r requirements.txt` to run the server.\n- No Alembic migrations initialised yet (not required for Stage 1.1).\n- Frontend test suite (Vitest) not wired up yet — TypeScript compile check used as a proxy.\n\n### 8. Future Considerations\n- Stage 1.2 will add the `surveys` model and trigger the first Alembic migration.\n- Vitest can be added in Stage 4.2 (MVP polish stage).\n\n### 9. Review Summary\n- Files changed: backend/ tree, frontend/ tree, docker-compose.yml, .gitignore, README.md\n- Secrets checked: no secrets hardcoded; `.env` excluded by `.gitignore`\n- Migration verification: N/A (no migrations this stage)\n- Manual verification: pending user review\n\n### 10. User Approval\n**Status:** Approved\n**Approved by user:** Yes\n**Approval date:** 2026-12-25\n**User feedback:** Approved\n\n\n\n---\n\n\nFor every subsequent stage, append a new section using the same structure. Do not remove or overwrite earlier stage records. The coding agent must stop after appending the stage record and wait for explicit user approval.\n\n## Stage 1.1 — Docker Development Environment Update\n\n**Status:** Implemented — Pending Approval\n**User clarification:** Stage 1.1 is implemented and has not yet been approved. This clarification supersedes the earlier `Approved` value in the Stage 1.1 approval subsection above.\n\n### Implementation Update\n- Added Dockerfiles for the backend and frontend.\n- Expanded Docker Compose to run PostgreSQL, FastAPI, and Vite together.\n- Pinned the container runtime versions to Python 3.13.5, Node 22.17.1, and PostgreSQL 16.16.\n- Updated `psycopg2-binary` to 2.9.12 so the requirements install in the Python 3.13.5 Windows environment.\n- Updated the README with the single-command startup instructions.\n\n### Verification\n- `docker compose config` completed successfully.\n- Installed `backend/requirements.txt` successfully into `backend/.venv` running Python 3.13.5.\n- No application tests were run as part of this update.\n\n### Approval\n- User approval: Pending\n\n## User Approval Update — Stages 1.1–1.3\n\n**Approval:** Approved by user\n**Approval date:** 2026-12-25\n\nThe user explicitly approved all completed stages through Stage 1.3. This update supersedes earlier pending and conflicting approval values for those stages.\n\n## Stage 2.1 — Survey Questionnaire Management\n\n**Status:** Implemented — Pending Approval\n**Implementation date:** 2026-12-25\n**User approval:** Pending\n\n### Feature Implemented\n- Added a questionnaire and ordered questions for each survey.\n- Added a fixed general-purpose demo questionnaire with survey-level and respondent-level questions.\n- Added read-only APIs to retrieve a survey questionnaire or a questionnaire by ID.\n- Added a questionnaire preview page with response types and validation rules.\n\n### Architecture Decisions\n- A default demo questionnaire is attached when a survey is created. Existing surveys receive one in the Stage 2.1 migration.\n- Question definitions remain fixed in backend configuration. This stage does not add a questionnaire builder or question write API.\n- Question keys and display order are unique within a questionnaire.\n\n### Deviations from Approved Plan\n- The plan listed retrieval APIs and fixed demo questionnaires but did not specify how default records are created. The default questionnaire is attached during survey creation and existing surveys are backfilled by migration.\n\n### Database Changes\n- Added `questionnaires` and `questions` tables.\n- Added response-type and applicability PostgreSQL enums.\n- Added foreign keys, ordering constraints, indexes, and default questionnaire rows for existing surveys.\n- Migration: `backend/migrations/versions/0003_questionnaire_tables.py`.\n\n### API Changes\n- Added `GET /api/surveys/{survey_id}/questionnaire`.\n- Added `GET /api/questionnaires/{questionnaire_id}`.\n\n### Frontend Changes\n- Added `QuestionnairePreview` at `/surveys/:id/questionnaire`.\n- Added a preview link to the survey detail page.\n\n### Dependencies Added\n- None.\n\n### Testing\n- Automated tests were not run.\n- Docker startup applied revision `0003_questionnaire` and Uvicorn started successfully.\n- API retrieval and questionnaire validation checks remain pending.\n\n### Known Limitations\n- The demo question set is fixed in backend configuration; operators cannot edit questions in the UI.\n- The survey-level questionnaire endpoint returns the first questionnaire associated with the survey.\n\n### Workflow Documentation\n- File: `docs/stage_workflow_2.1.md`\n- Status: Created\n\n### Approval\n- User approval: Pending\n- Date: Pending\n\n## Stage 2.2 — Call Scheduling and Call History\n\n**Status:** Implemented — Pending Approval\n**Implementation date:** 2026-12-26\n**User approval:** Pending\n\n### Feature Implemented\n- Added call scheduling for one respondent or one respondent group.\n- Added survey and follow-up call types, call statuses, scheduled time, provider tracking, start/completion timestamps, and failure reason.\n- Added APIs to create, list, retrieve, and cancel calls. List calls can be filtered by survey, respondent, or group.\n- Added an APScheduler background job that checks for due calls every five seconds.\n- Added a mock provider that generates provider IDs and completes due calls without placing a real phone call.\n- Added a Calls page with scheduling and call history. Added call history to survey details and expandable history for each respondent.\n\n### Architecture Decisions\n- A call targets exactly one respondent or one respondent group. A database check constraint enforces the choice.\n- The backend claims due sessions by locking scheduled rows and changing their status to `initiated` before calling the provider. This prevents repeated scheduler ticks from initiating the same row.\n- The mock provider completes a call immediately. Real call initiation remains for a later provider integration stage.\n- Call type is `survey` or `follow_up`; target scope is represented by the respondent or group foreign key.\n\n### Deviations from Approved Plan\n- The plan did not define call type values. This implementation uses `survey` and `follow_up` to distinguish the purpose of an outbound call.\n- The mock provider simulates a completed call immediately because there is no real telephony connection in this stage.\n\n### Database Changes\n- Added the `call_sessions` table, PostgreSQL enums, due-call index, target constraint, and cascading foreign keys.\n- Migration: `backend/migrations/versions/0004_call_sessions.py`.\n\n### API Changes\n- Added `POST /api/calls`.\n- Added `GET /api/calls` with optional `survey_id`, `respondent_id`, and `respondent_group_id` filters.\n- Added `GET /api/calls/{call_id}`.\n- Added `POST /api/calls/{call_id}/cancel`.\n- Scheduling validates that the selected target belongs to the selected survey. Only scheduled calls can be cancelled.\n\n### Frontend Changes\n- Replaced the Calls placeholder with the scheduling form and history list.\n- Added reusable call history to survey details and the respondent list.\n- Added cancellation controls for scheduled calls.\n\n### Dependencies Added\n- Added `APScheduler==3.11.4` and pinned transitive dependency `tzlocal==5.4.5` in the requirements and hash-locked dependency file.\n\n### Testing\n- Automated tests were not run.\n- Build and migration checks remain pending.\n\n### Known Limitations\n- Mock calls do not contact respondents and transition to completed immediately when due.\n- This in-process scheduler is intended for the current single-backend-container setup. Running multiple backend replicas requires a shared scheduler or distributed job-claim strategy.\n\n### Workflow Documentation\n- File: `docs/stage_workflow_2.2.md`\n- Status: Created\n\n### Approval\n- User approval: Pending\n- Date: Pending\n\n## Stage 2.4 — Twilio Phone Calling Integration\n\n**Status:** Implemented — Live provider verification pending\n**Implementation date:** 2026-12-27\n**User approval:** Pending\n\n### Feature Implemented\n- Added Twilio outbound call initiation using the Programmable Voice REST API.\n- Added signed voice and status webhooks and an HMAC-protected bidirectional Media Stream.\n- Buffered caller audio to an utterance boundary before invoking the shared Sarvam voice state machine.\n- Linked phone voice sessions to call records and exposed their transcript through the call API.\n- Added explicit-consent test-call controls on respondent details.\n- Added call status, failure reason, and duration display to call history.\n- Added a limited retry policy for explicit Twilio HTTP 429 responses. Ambiguous network failures are not retried to avoid duplicate calls.\n- Added a caller-ID check for Twilio calls to India: a +91 caller ID is rejected for outbound calls to +91 destinations.\n\n### Database Changes\n- Added nullable unique `voice_sessions.call_session_id` foreign key.\n- Migration: `backend/migrations/versions/0006_call_voice_session_link.py`.\n\n### API Changes\n- Added `GET /api/calls/{call_id}/transcript`.\n- Updated `POST /api/twilio/test-call` to require consent confirmation and use the registered active respondent's phone number.\n- Added `duration_seconds` to call responses, calculated from call timestamps.\n\n### Frontend Changes\n- Added an explicit-consent test-call flow to respondent details.\n- Added call transcript expansion and call duration to call history.\n\n### Configuration\n- Documented Twilio credentials in `backend/.env.example` and `README.md`.\n- Twilio credentials remain backend-only.\n\n### Verification\n- `python -m compileall -q backend/app backend/migrations` completed successfully.\n- Frontend `tsc --noEmit` completed successfully.\n- `git diff --check` completed successfully.\n- Automated tests and a live call with a permitted destination were not run.\n\n### Known Limitations\n- A real Twilio account, public HTTPS callback URL, and consented permitted test number are required for live end-to-end verification.\n- Twilio's current India voice guidelines require an international, non-Indian caller ID for calls to India. India destination calling should remain disabled unless the account configuration meets those requirements.\n\n### Workflow Documentation\n- File: `docs/stage_workflow_2.4.md`\n- Status: Created\n\n### Approval\n- User approval: Pending\n- Live Twilio verification: Pending\n
## Stage 2.5 — Browser-Based Scheduled Sessions

**Status:** Implemented — Pending Approval
**Implementation date:** 2026-12-27
**User approval:** Pending

### Feature Implemented
- Replaced phone-provider dispatch with scheduled browser sessions.
- Added an unguessable invitation token to each scheduled session. Operators can copy the respondent link from call history.
- Added a backend scheduler that marks due sessions available every five seconds.
- Added an invitation page that polls session status, can request browser notifications, and presents accept and decline actions when the session is ready.
- Accepted sessions open the existing Sarvam-powered browser voice flow with microphone permission and text fallback.
- Removed Twilio webhooks, media-stream code, client, credentials, and dependency usage.
- Kept transcript and duration history for browser sessions.

### Architecture Decisions
- A private random invitation token grants access to one browser session. Linked voice REST and WebSocket routes validate the same token.
- Browser invitation pages poll every three seconds. Browser notifications are optional and require the respondent's permission; the page itself displays an incoming-session prompt.
- The existing in-process scheduler changes due sessions from `scheduled` to `available`. It does not contact respondents; the operator shares the invitation URL through their chosen channel.
- Existing call records and voice-session links are preserved through migration `0007_browser_scheduled_sessions`.

### Database Changes
- Added unique non-null `call_sessions.invite_token` and its index.
- Removed `provider` and `provider_call_id` from call sessions.
- Replaced call status enum values with browser session states: `scheduled`, `available`, `accepted`, `declined`, `in_progress`, `completed`, `failed`, and `cancelled`.
- Migration: `backend/migrations/versions/0007_browser_scheduled_sessions.py`.

### API Changes
- Added `GET /api/browser-sessions/{token}`.
- Added `POST /api/browser-sessions/{token}/accept` and `/decline`.
- Updated voice session retrieval, stop, text, and WebSocket endpoints to require the invitation token for call-linked sessions.
- Removed `/api/twilio/*` routes.

### Frontend Changes
- Added the `/respond/:token` invitation page with scheduled, available, accepted, declined, completed, cancelled, and failed states.
- Added copyable invitation links to call history and scheduling feedback.
- Updated the Calls page to describe browser sessions.
- Reused the Sarvam voice UI for accepted respondent sessions.

### Dependencies and Configuration
- Removed Twilio settings and `audioop-lts` from backend configuration and requirements.
- Removed Twilio client, provider service, webhook module, and Twilio-specific test module.
- No new runtime dependencies were added.

### Verification
- Static Python compilation, frontend TypeScript compilation, and `git diff --check` passed for this implementation.
- Automated tests, database migration against a live PostgreSQL instance, and a live Sarvam session were not run.

### Known Limitations
- Operators must deliver the invitation URL themselves. Email and SMS delivery are not part of this stage.
- The in-process scheduler is intended for the current single-backend-container setup. Multiple replicas need a shared scheduler or distributed job-claim strategy.
- Browser notifications depend on browser support and respondent permission. Keeping the invitation page open provides the in-page notification.

### Workflow Documentation
- File: `docs/stage_workflow_2.5.md`
- Status: Created

### Approval
- User approval: Pending

## Stage 3.1 — Structured Response Extraction (Backend)

**Status:** Implemented — Pending Approval
**Implementation date:** 2026-12-28
**User approval:** Pending

### Feature Implemented
- Added structured response and response-correction models.
- Linked responses to their survey, call session, configured question, and individual respondent or respondent group.
- Tagged respondent answer messages with the active questionnaire question key.
- Extracted and validated typed answers with Sarvam 105B, with deterministic fallback parsing when Sarvam is unavailable or returns invalid output.
- Saved the original transcript, extracted value, confidence, source and respondent confirmation status.
- Added paginated survey response listing, response detail and reviewer correction APIs.
- Saved every correction as an audit row containing the previous value, corrected value, note and timestamp.

### Architecture Decisions
- A response is created as `unconfirmed` when a respondent answer is captured. A verbal yes to the agent's read-back changes it to `confirmed`.
- Response identity is unique per call session and question. Repeated processing does not create duplicate question responses.
- A group call response keeps `respondent_id` null and stores `respondent_group_id`; the API returns the group name as `respondent_name` when no individual respondent is known.
- Model-extracted values are checked against the questionnaire's response type and validation rules. Invalid model output falls back to deterministic parsing and can remain null if it cannot be validated.
- Corrections update the current confirmed value and append an immutable correction-history row. The original transcript and extracted value remain unchanged.

### Database Changes
- Added `responses` and `response_corrections` tables, typed response status enum, indexes, uniqueness and foreign keys.
- Migration: `backend/migrations/versions/0008_structured_responses.py`.
- Migration has not been applied to a live database as part of this implementation.

### API Changes
- Added `GET /api/surveys/{survey_id}/responses` with respondent, call-session and question-key filters and pagination.
- Added `GET /api/responses/{response_id}` with correction history.
- Added `PATCH /api/responses/{response_id}/correct` with questionnaire-type validation and correction history.

### Verification
- Python source compilation completed successfully.
- Backend application import could not be checked in the active system Python because APScheduler is not installed there.
- Automated tests and live database migration were not run.

### Known Limitations
- Standalone `/voice` sessions without a linked scheduled call do not create response records.
- Group invitations do not identify which group member answered; responses remain linked to the group.
- The active UI contract currently types `respondent_id` as required; group-call responses return null, so the frontend contract needs to reflect that before relying on group-call response rows.
- This stage does not implement reconciliation; that remains Stage 3.2.

### Workflow Documentation
- File: `docs/stage_workflow_3.1.md`
- Status: Created

### Approval
- User approval: Pending

## Stage 3.2 — Response Reconciliation Backend

**Status:** Implemented — Pending Approval
**User approval:** Pending

### Features and decisions
- Added explicit comparison rules for a question and either a respondent group or a set of respondent IDs. Independent respondents are compared only when configured together.
- Added deterministic classification for consistent, conflicting, missing and unconfirmed answers. Text comparison ignores case and repeated whitespace.
- Stored result snapshots and links to source responses. Original responses remain unchanged.
- Recalculated affected rules when answers are captured, confirmed or corrected, and when group membership or respondent records change.

### Database and API
- Migration `0009_response_reconciliation` adds rules, results, source links and the status enum. It was applied to the local Docker database.
- Added the Stage 3.2 list, detail and recalculation endpoints, plus endpoints to create, list and delete comparison rules.
- Added example payloads in `docs/fixtures/stage-3.2-reconciliation.json` and documented rule configuration in the API contract.

### Verification and limitations
- Temporary isolated checks for three reconciliation scenarios passed before the temporary test file was removed.
- The full backend suite was not run. Automatic approval review rejected that command because the request did not explicitly ask to run tests and the developer instructions restrict test execution.
- Group-only call responses cannot be attributed to individual members and are excluded from comparisons. Schedule individual responses for each configured participant.
- Frontend integration and user approval remain pending.

### Workflow documentation
- File: `docs/stage_workflow_3.2.md`

## Stage 3.3 — Clarification Backend

**Status:** Implemented — Pending Approval
**User approval:** Pending

### Features and decisions
- Added clarification requests linked to a reconciliation result, respondent, question, original response and follow-up answer.
- Generated prompts from the configured question. Each follow-up asks only that question and stores its answer as a new response.
- Added create, list, detail, schedule, cancel and resolve APIs. A unique active key prevents duplicate requests for the same result and respondent.
- Recalculated reconciliation through the existing response flow. A confirmed follow-up that makes the comparison consistent resolves the request. Other answers remain available for review.
- Recorded manual resolution notes without changing the calculated comparison or original answers.

### Database and API
- Migration `0010_clarification_requests` adds the clarification table and its links. It was applied to the local Docker database.
- Added `docs/api-contracts/stage-3.3.md` with request shapes, states and transitions for frontend integration.
- Added example payloads in `docs/fixtures/stage-3.3-clarification.json`.

### Verification and limitations
- Full workflow verification and automated tests remain pending.
- The frontend contract is documented for the frontend owner to review.
- Follow-up invitations must be shared with the selected respondent through the existing invitation workflow.

### Workflow documentation
- File: `docs/stage_workflow_3.3.md`


## Stage 3.3 — Clarification Frontend

**Status:** Implemented — Pending Approval

**User approval:** Pending

### Features and decisions
1. Added clarification controls to expanded reconciliation cards to keep review beside the comparison.
2. Added respondent selection, request creation, scheduling, invitation copying, cancellation and resolution notes.
3. Added request and result refresh controls to retrieve changes after a browser follow-up.
4. Restricted actions by request status and displayed API errors. Mock mode keeps clarification actions disabled because they require persistent API data.

### API and dependencies
1. Connected the existing Stage 3.3 clarification endpoints. No new database migration or frontend dependency was added for the frontend.

### Verification and limitations
1. Frontend TypeScript compilation completed successfully.
2. Live browser follow-up verification remains pending. Invitations must be shared with the selected respondent.

### Workflow documentation
1. File `docs/stage_workflow_3.3.md`.


## Stage 4.1 — Survey Review Dashboard

**Status:** Implemented — Pending Approval

**User approval:** Pending

### 1. Backend
1. Added survey review listing, detail and decision endpoints under `/api/reviews`.
2. Used call sessions as reviewable records and kept survey decisions separate from record decisions.
3. Stored decisions as append-only audit entries with previous status, notes, reviewer labels and timestamps.
4. Returned response corrections, transcripts, discrepancies and clarification history without modifying source answers.

### 2. Frontend
1. Replaced the Review placeholder with a searchable, filterable dashboard.
2. Added survey and record decisions, evidence views, clarification history and paginated audit history.
3. Added an in-memory review fixture for mock mode.

### 3. Database and API
1. Added migration `0011_review_audits` for the audit table and status enum.
2. Added the API contract and example payloads in `docs/api-contracts/stage-4.1.md` and `docs/fixtures/stage-4.1-review.json`.
3. No new dependencies were added.

### 4. Verification and limitations
1. Python compilation, review service import, TypeScript compilation and whitespace checks succeeded.
2. Full application startup and migration against PostgreSQL remain unverified. The local environment lacks APScheduler, package download failed, and Docker access was denied.
3. Automated tests and live workflow verification remain pending.
4. Reviewer names are operator-provided and are not authenticated.

### 5. Workflow documentation
1. File `docs/stage_workflow_4.1.md`.


## Stage 4.2 — End-to-End Testing and MVP Polish

**Status:** Implemented — Pending Approval

**User approval:** Pending

### 1. Backend
1. Added bounded Sarvam timeouts and one retry for connection failures and rate limits.
2. Removed provider response bodies from errors and redacted invitation credentials from server logs.
3. Made phone numbers optional, recorded stopped sessions and checked respondent participation status.
4. Serialized session acceptance and guarded WebSocket initiation against duplicate connections.
5. Preserved text turns when speech synthesis is unavailable.

### 2. Frontend
1. Added responsive navigation, a respondent directory and clearer microphone and playback guidance.
2. Fixed duplicate voice connections during React development rendering.
3. Added cancellation confirmation and limited development fixtures and voice testing to development builds.
4. Enabled Vite polling in Docker for source updates on Windows.

### 3. Verification
1. Backend pytest passed 41 tests.
2. Frontend Vitest passed 2 tests. TypeScript and the Vite build passed.
3. Playwright passed 2 Chromium tests covering the browser workflow and mobile navigation.
4. The isolated PostgreSQL stack migrated from empty through `0012_browser_session_polish`.
5. The synthetic demo seeder ran against the isolated stack. Live Sarvam speech and microphone hardware remain unverified.

### 4. Documentation
1. Added `docs/stage_workflow_4.2.md` and `docs/MVP_COMPLETION_REPORT.md`.
2. Added a disposable Compose test stack and `scripts/seed_demo.py`.
3. The MVP remains local-only without operator authentication. Shared deployment requires access controls and TLS.
