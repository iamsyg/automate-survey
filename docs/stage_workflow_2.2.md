# Stage 2.2 — Implementation Workflow

## Feature: Call Scheduling and Call History

### Schedule a Call

- **API:** `POST /api/calls`

1. The Calls page loads surveys with `surveyService.list()`.
2. The selected survey loads its respondents and groups through `respondentService`.
3. The operator selects one respondent or one group, a call type, and a date and time.
4. `callService.create()` sends the target and scheduled time to the calls API.
5. `CallCreate` validates that exactly one target is selected and that the date includes a timezone.
6. `call_service.create_call()` checks that the survey and target exist and belong together.
7. The service stores a `scheduled` call session with the `mock` provider.
8. The API returns the saved call session and the Calls page refreshes call history.

### Dispatch a Due Call

1. FastAPI starts an APScheduler background scheduler during application lifespan.
2. APScheduler runs `process_due_calls()` every five seconds.
3. The service selects due `scheduled` rows with a database row lock and `skip_locked`.
4. The service marks claimed rows `initiated` and commits before contacting the provider.
5. `MockCallProvider.initiate()` returns a mock provider call ID without placing a real call.
6. The service marks a successful mock call `completed`; provider errors mark it `failed` with a reason.
7. Later scheduler ticks only select rows still in `scheduled` state, preventing duplicate initiation.

### Read and Cancel Calls

- **APIs:** `GET /api/calls`, `GET /api/calls/{call_id}`, `POST /api/calls/{call_id}/cancel`

1. The Calls page or `CallHistory` requests calls, optionally filtered by survey, respondent, or group.
2. `call_service.list_calls()` returns records ordered by scheduled time.
3. The Calls page displays each call's target, type, scheduled time, provider, and status.
4. `CallHistory` appears on survey details and can be expanded for each respondent.
5. The operator can cancel a call only while its status is `scheduled`.
6. `call_service.cancel_call()` returns a conflict response if dispatch already started.

### Database Migration

- **File:** `backend/migrations/versions/0004_call_sessions.py`

1. The backend container runs `alembic upgrade head` before starting FastAPI.
2. Alembic creates call type and call status enums and the `call_sessions` table.
3. The migration adds target validation, foreign keys, and an index for due scheduled calls.
