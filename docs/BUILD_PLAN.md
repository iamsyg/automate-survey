# AI Survey Platform — MVP Build Plan

## 1. What Are We Building?

An AI-powered, multilingual voice survey platform that allows organisations to create surveys, contact respondents through AI voice agents, collect answers through natural conversations, convert responses into structured records, and analyse inconsistencies across responses.

The platform aims to reduce the operational effort involved in conducting surveys, collecting information, following up with respondents, and validating collected data.

### Core Problem

Traditional surveys often require manual coordination, repeated follow-ups, manual data entry, and time-consuming response verification.

Respondents may be unavailable, provide incomplete answers, misunderstand questions, or provide conflicting information.

The platform aims to automate much of this process through conversational AI while retaining human oversight.

### Example Use Case

Consider an organisation conducting a household survey involving three respondents.

1. An operator creates a survey.
2. The operator configures the questionnaire.
3. Three respondents are registered under the same respondent group.
4. The AI voice agent contacts the primary respondent.
5. The system collects and structures the responses.
6. Other respondents are contacted when required.
7. The platform compares relevant responses.
8. Missing or conflicting information is identified.
9. The system requests clarification where necessary.
10. A reviewer examines the consolidated responses and makes the final decision.

The same platform should also support surveys where respondents are independent and do not belong to a group.

### MVP Objective

Build a working application that demonstrates this complete workflow:

1. Create a survey.
2. Configure its questionnaire.
3. Register respondents.
4. Optionally organise respondents into groups.
5. Schedule and initiate voice calls.
6. Conduct conversational surveys.
7. Extract structured responses.
8. Store responses against the correct respondents and questions.
9. Reconcile responses where applicable.
10. Identify missing or conflicting information.
11. Request clarification.
12. Allow a reviewer to examine consolidated survey records.

**The MVP is a generic survey platform. It must not be hardcoded for any particular industry, organisation or survey type.**

---

# 2. Implementation Phases and Stages

Each stage implements one feature or a tightly related vertical slice.

A stage must include its frontend, backend, database changes, API integration and tests wherever applicable.

The agent must not start the next stage until the user explicitly approves the completed stage.

## PHASE 1 — Application Foundation and Survey Management

**Goal:** Establish the application and implement the basic survey and respondent management functionality.

### Stage 1.1 — Project Setup and Application Foundation

**Feature:** Establish the frontend, backend and database connection.

Backend implementation:
- Initialise FastAPI.
- Configure environment variables using Pydantic Settings.
- Configure SQLAlchemy.
- Configure PostgreSQL connection.
- Add database session management.
- Create health-check endpoint: `GET /api/health`.
- Configure CORS for the React development server.
- Add consistent error response handling.

Frontend implementation:
- Initialise React with Vite.
- Configure React Router.
- Set up Tailwind CSS.
- Create a common application layout.
- Add sidebar navigation.
- Add header and main content area.
- Create a dashboard placeholder.
- Configure Axios with the backend base URL.

Infrastructure:
- Create Docker Compose configuration for PostgreSQL.
- Add backend and frontend development instructions.
- Add `.env.example` files.
- Ensure secrets are not committed.

Acceptance criteria:
- `docker compose up` starts PostgreSQL.
- FastAPI connects to PostgreSQL.
- React application starts.
- React can call the health endpoint.
- No API keys or secrets are hardcoded.

Database changes:
- None beyond initial database setup.

After completion:
- Run frontend and backend checks.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_1.1.md`.
- Stop and request approval.

### Stage 1.2 — Survey Management

**Feature:** Create, view, edit and delete surveys.

Backend implementation:
- Create the `surveys` SQLAlchemy model.
- Fields:
  - id
  - name
  - description
  - survey_type
  - status
  - default_language
  - created_at
  - updated_at
- Add Pydantic schemas.
- Create CRUD APIs:
  - `POST /api/surveys`
  - `GET /api/surveys`
  - `GET /api/surveys/{id}`
  - `PATCH /api/surveys/{id}`
  - `DELETE /api/surveys/{id}`
- Add pagination and basic search.
- Generate Alembic migration.

Frontend implementation:
- Build survey listing page.
- Display survey name, type, status and creation date.
- Build create-survey form.
- Build edit-survey form.
- Build survey detail page.
- Add form validation.
- Add loading, empty and error states.
- Connect all forms to the backend.

Acceptance criteria:
- A user can create a survey.
- The survey appears in the listing.
- The user can view and edit survey information.
- Deletion follows safe database relationship rules.
- Survey data persists after refreshing the page.

After completion:
- Test all CRUD operations.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_1.2.md`.
- Stop for approval.

### Stage 1.3 — Respondent and Group Management

**Feature:** Register respondents and optionally organise them into groups.

Backend implementation:
- Create `respondents` model.
- Fields:
  - id
  - survey_id
  - full_name
  - phone_number
  - email (optional)
  - preferred_language
  - status
  - created_at
  - updated_at
- Create `respondent_groups` model.
- Fields:
  - id
  - survey_id
  - group_name
  - description (optional)
  - created_at
- Create a group membership relationship between respondents and groups.
- A respondent may belong to a group when the survey requires grouping.
- Support a primary respondent or contact for a group where applicable.
- Add APIs:
  - `POST /api/surveys/{id}/respondents`
  - `GET /api/surveys/{id}/respondents`
  - `PATCH /api/respondents/{id}`
  - `DELETE /api/respondents/{id}`
  - `POST /api/surveys/{id}/groups`
  - `GET /api/surveys/{id}/groups`
  - `POST /api/groups/{id}/respondents`
  - `GET /api/groups/{id}/respondents`
- Validate that respondents and groups belong to the same survey.
- Prevent duplicate or invalid group memberships.
- Generate migrations.

Frontend implementation:
- Add a respondents section to survey details.
- Build add-respondent form.
- Build edit-respondent form.
- Display registered respondents.
- Add respondent group creation.
- Allow assigning respondents to groups.
- Display group membership.
- Allow selecting a primary contact for a group.

Acceptance criteria:
- A survey can contain multiple respondents.
- Respondents can participate independently.
- Respondents can optionally belong to groups.
- Group membership is linked to the correct survey.
- A primary group contact can be selected where applicable.

After completion:
- Test respondent CRUD and group membership.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_1.3.md`.
- Stop for approval.

---

## PHASE 2 — Questionnaire and Voice Collection

**Goal:** Allow operators to configure questionnaires, schedule calls and collect information through conversational AI.

### Stage 2.1 — Survey Questionnaire Management

**Feature:** Define the questionnaire that the voice agent will follow.

Backend implementation:
- Create a questionnaire configuration associated with a survey.
- Create a `questions` model or equivalent structured configuration.
- Each question should contain:
  - id
  - questionnaire_id
  - question_key
  - question_text
  - response_type
  - applicable_to
  - required
  - validation_rules
  - display_order
- Support response types:
  - text
  - integer
  - boolean
  - choice
- Support survey-level and respondent-level questions.
- Support fixed demo questionnaires.
- Expose APIs:
  - `GET /api/surveys/{id}/questionnaire`
  - `GET /api/questionnaires/{id}`
- Validate questionnaire configuration.

Frontend implementation:
- Create a questionnaire preview page.
- Display survey-level and respondent-level questions.
- Display question type and validation rules.
- Keep the questionnaire fixed and configurable through backend data.
- Do not implement a complex questionnaire builder.

Acceptance criteria:
- The application can retrieve a questionnaire.
- Questions are ordered correctly.
- Each question has a valid response type.
- The questionnaire distinguishes survey-level and respondent-level questions.
- The questionnaire is associated with the correct survey.

After completion:
- Test questionnaire retrieval and validation.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_2.1.md`.
- Stop for approval.

### Stage 2.2 — Call Scheduling and Call History

**Feature:** Schedule calls for individual respondents and respondent groups.

Backend implementation:
- Create `call_sessions` model.
- Fields:
  - id
  - survey_id
  - respondent_id (nullable for group-level calls)
  - respondent_group_id (nullable)
  - call_type
  - scheduled_at
  - status
  - provider
  - provider_call_id
  - started_at
  - completed_at
  - failure_reason
- Suggested statuses:
  - scheduled
  - initiated
  - ringing
  - in_progress
  - completed
  - failed
  - cancelled
- Implement APIs:
  - `POST /api/calls`
  - `GET /api/calls`
  - `GET /api/calls/{id}`
  - `POST /api/calls/{id}/cancel`
- Implement APScheduler to find due calls.
- Prevent duplicate call initiation.
- Implement a provider interface with a mock provider initially.

Frontend implementation:
- Build call scheduling form.
- Select survey.
- Select an individual respondent or respondent group.
- Choose call type.
- Select date and time.
- Display scheduled calls.
- Display call status.
- Add cancellation functionality.
- Add call history to survey and respondent details.

Acceptance criteria:
- A call can be scheduled.
- A scheduled call is persisted.
- The scheduler detects due calls.
- The mock provider updates call status.
- Duplicate calls are not initiated by repeated scheduler execution.

After completion:
- Test scheduling, cancellation and status transitions.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_2.2.md`.
- Stop for approval.

### Stage 2.3 — Browser-Based Voice Conversation

**Feature:** Implement a working voice conversation without depending on real phone calls.

This stage allows voice functionality to be developed and tested before telephony integration.

Backend implementation:
- Create a voice session service.
- Implement WebSocket communication between React and FastAPI.
- Integrate Sarvam STT, LLM and TTS.
- Use the official Sarvam SDK or supported APIs.
- Implement a conversation state machine:
  - INITIAL_GREETING
  - LANGUAGE_SELECTION
  - PURPOSE_AND_CONSENT
  - QUESTIONNAIRE
  - ANSWER_CAPTURE
  - ANSWER_CONFIRMATION
  - COMPLETED
- Load questions from the configured questionnaire.
- Maintain conversation context.
- Store session messages and timestamps.
- Do not allow the LLM to invent questions.
- Use deterministic application logic to control question progression.

Frontend implementation:
- Build a voice testing page.
- Add microphone permission handling.
- Add start and stop conversation controls.
- Display the AI's spoken question as text.
- Display the user's transcribed response.
- Show current conversation status.
- Play generated audio.
- Display errors and connection status.

Acceptance criteria:
- The user can start a browser-based voice conversation.
- The AI asks predefined questionnaire questions.
- The user responds through a microphone.
- Responses are transcribed and processed.
- The AI speaks the next question.
- The conversation stops at completion.
- The application does not require Twilio.

After completion:
- Test Hindi and English first.
- Test at least one Hinglish conversation.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_2.3.md`.
- Stop for approval.

### Stage 2.4 — Twilio Phone Calling Integration

**Feature:** Connect the voice agent to actual telephone calls.

Backend implementation:
- Create a Twilio integration service.
- Use Twilio Programmable Voice and Media Streams.
- Implement outbound call initiation through the provider interface.
- Implement webhook endpoints for call events.
- Implement a secure WebSocket endpoint for media streams.
- Connect incoming audio to the Sarvam/Pipecat voice pipeline.
- Return generated speech to the caller.
- Update call statuses using provider callbacks.
- Validate webhook signatures.
- Handle busy, unanswered, rejected and failed calls.
- Add timeout and retry rules.

Frontend implementation:
- Add a test-call action to respondent details.
- Allow a test call to an explicitly consented test number.
- Display call status and duration.
- Display call completion or failure.
- Display the call transcript if enabled.

Acceptance criteria:
- An authorised test call can be initiated.
- The caller can have a two-way conversation with the agent.
- Audio is transmitted correctly.
- Call status is updated.
- Failed calls do not create duplicate response records.
- API credentials are stored only on the backend.

Important:
- Validate Twilio's India-specific calling restrictions and permitted caller-ID setup before enabling outbound calls to Indian numbers.
- Do not bypass telecom regulations.
- Keep browser simulation as the fallback when phone calling is unavailable.

After completion:
- Test with a permitted test number.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_2.4.md`.
- Stop for approval.


### Stage 2.5 — Remove Twilio and Implement Browser-Based Scheduled Sessions

- Person 1 (Backend): Remove Twilio SDK, credentials, webhooks and media-stream endpoints. Update the session model and APIs. Implement scheduled-session detection and make sessions available to respondents in their browser.
- Person 2 (Frontend): Remove Twilio-specific UI. Implement incoming-session notifications, accept/decline controls, microphone permissions and the browser voice-call interface.
- Integration: Connect the browser session to the existing Sarvam STT, LLM and TTS pipeline.
- Acceptance criteria: A scheduled session triggers an in-browser notification, the respondent can accept or decline, and the AI conducts the configured questionnaire without Twilio or a phone number.

---

## PHASE 3 — Structured Data Collection and Reconciliation

**Goal:** Convert browser voice conversations into structured survey records and identify inconsistencies where applicable.

### Collaboration Rules for Phase 3

Each stage is divided into independently implementable backend and frontend work.

- **Person 1 owns backend implementation:** database models, migrations, services, APIs and backend tests.
- **Person 2 owns frontend implementation:** pages, components, API client integration, state handling and frontend tests.
- Both people must agree on the API contract before implementation starts.
- Person 2 must use documented mock responses or fixtures and must not wait for Person 1's backend.
- Person 1 must use API examples and automated tests and must not wait for Person 2's UI.
- Each person must work in their assigned files or clearly separated modules.
- Integration happens after both independent parts meet their completion criteria.
- Shared changes to API contracts, database ownership or architecture require agreement before implementation.
- A stage is complete only after integration tests pass and the user approves it.

### Stage 3.1 — Structured Response Extraction

**Feature:** Convert completed browser voice conversations into structured database records.

**Person 1 — Backend responsibilities:**
- Create or update the `responses` model and Alembic migration.
- Store `survey_id`, `respondent_id`, optional `respondent_group_id`, `call_session_id`, `question_id`, `raw_transcript`, `extracted_value`, optional `confirmed_value`, optional `confidence_score`, source and timestamps.
- Implement an extraction service that accepts a completed conversation and the questionnaire schema.
- Extract answers against configured question keys.
- Use Sarvam 105B for semantic extraction where appropriate.
- Validate extracted values with Pydantic and deterministic validation rules.
- Preserve original transcripts and extracted values.
- Store corrections separately; never silently overwrite an earlier value.
- Expose APIs to list and retrieve responses for a survey, respondent or call session.
- Provide stable response schemas and example JSON fixtures before frontend integration.
- Add backend unit and API tests.

**Person 2 — Frontend responsibilities:**
- Build the survey responses page using the agreed API contract.
- Display respondent, question, extracted answer and source call.
- Display transcript and extracted value together.
- Distinguish unconfirmed, confirmed and corrected values.
- Add loading, empty, error and retry states.
- Add reviewer correction controls only if supported by the agreed API contract.
- Develop against mock response fixtures before the backend is ready.
- Add component and interaction tests.

**Shared API contract:**
- Agree on response list/detail endpoints, pagination, filters, response JSON shape and error format before either person starts implementation.
- Keep the contract in `docs/api-contracts/stage-3.1.md`.
- Person 1 owns backend conformance; Person 2 owns frontend conformance.

**Acceptance criteria:**
- Responses are linked to the correct survey, respondent, question and browser call session.
- Extracted values follow the questionnaire schema.
- Original transcripts remain available.
- Corrections preserve previous values and history.
- The frontend works with fixtures and then with the real API.
- Backend and frontend tests pass independently; integration tests pass together.

**After completion:**
- Run backend, frontend and integration tests.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.1.md`.
- Record both owners' completion and any deviations.
- Set approval to `Pending` and stop for approval.

### Stage 3.2 — Response Reconciliation

**Feature:** Compare relevant responses and identify inconsistencies only where reconciliation is configured.

**Person 1 — Backend responsibilities:**
- Create or update the `reconciliation_results` model and migration.
- Store survey, optional respondent group, question, status, compared values, explanation and timestamps.
- Implement deterministic reconciliation rules.
- Support `consistent`, `needs_clarification`, `incomplete` and `human_review` statuses.
- Identify missing responses and conflicting values.
- Link every result to its source responses.
- Support comparisons within configured respondent groups and explicitly configured independent respondents.
- Recalculate results when a response is corrected or confirmed.
- Expose list/detail and refresh/recalculate APIs.
- Provide fixtures for consistent, conflicting and incomplete cases.
- Add backend unit and API tests.

**Person 2 — Frontend responsibilities:**
- Build the reconciliation overview and discrepancy detail views.
- Display question, compared answers, respondent labels, source-response links and explanation.
- Display status and unresolved filters.
- Show missing answers separately from conflicting answers.
- Add refresh/recalculate controls only where supported by the API.
- Develop against fixtures for all reconciliation statuses.
- Add component and interaction tests.

**Shared API contract:**
- Agree on result fields, source-response references, status values, filters and recalculation behaviour.
- Store the contract in `docs/api-contracts/stage-3.2.md`.

**Mandatory rules:**
- Do not treat every difference as fraud.
- Do not assume the majority response is correct.
- Do not use an LLM as the sole reconciliation engine.
- Do not match respondents solely by their names.
- Preserve original answers.
- Compare only questions configured for reconciliation.
- Do not assume independent respondents should agree.

**Acceptance criteria:**
- Consistent, conflicting and incomplete cases are classified correctly.
- Every discrepancy includes evidence and source-response references.
- Corrections trigger recalculation.
- The UI presents the backend result without inventing its own reconciliation logic.
- Independent tests and joint integration tests pass.

**After completion:**
- Test consistent, conflicting and incomplete scenarios.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.2.md`.
- Set approval to `Pending` and stop for approval.

### Stage 3.3 — Clarification and Browser Follow-Up Sessions

**Feature:** Request clarification when a discrepancy or incomplete response is detected, using the browser session workflow rather than telephone calls.

**Person 1 — Backend responsibilities:**
- Create clarification records linked to reconciliation results and source responses.
- Identify the respondent or respondents requiring clarification.
- Generate a targeted clarification prompt from a predefined template and the relevant question context.
- Create a follow-up browser call session using the existing call-session service.
- Link the follow-up session to the original clarification request and reconciliation result.
- Prevent duplicate active clarification requests for the same unresolved issue.
- Update reconciliation status when a new answer is received.
- Expose APIs to create, list, retrieve, schedule, cancel and resolve clarification requests.
- Provide API fixtures and backend tests.

**Person 2 — Frontend responsibilities:**
- Add a clarification action to discrepancy details.
- Allow the reviewer to select the respondent and review the proposed clarification question.
- Allow the reviewer to schedule a browser follow-up session.
- Display pending, scheduled, completed and resolved clarification history.
- Show the respondent's pending browser session in the browser call interface.
- Develop against fixtures and add frontend tests.

**Shared API contract:**
- Agree on clarification states, scheduling fields, session linkage, request/response shapes and error handling.
- Store the contract in `docs/api-contracts/stage-3.3.md`.

**Acceptance criteria:**
- A discrepancy can generate a clarification request.
- A reviewer can select the respondent and schedule a browser follow-up.
- The respondent can accept and complete the browser session.
- New answers are linked to the original issue.
- Resolved discrepancies are updated; unresolved ones remain available for review.
- Duplicate active clarification requests are prevented.

**After completion:**
- Test the complete clarification workflow.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.3.md`.
- Set approval to `Pending` and stop for approval.

---

## PHASE 4 — Review and MVP Completion

**Goal:** Deliver a complete survey creation, browser-based collection, response extraction, reconciliation and human-review workflow.

### Stage 4.1 — Survey Review Dashboard

**Feature:** Review consolidated survey records and record human decisions.

**Person 1 — Backend responsibilities:**
- Implement or update the review service.
- Expose:
  - `GET /api/reviews`
  - `GET /api/reviews/{survey_id}`
  - `PATCH /api/reviews/{survey_id}`
- Support `pending`, `reviewed` and `needs_verification` statuses.
- Store reviewer notes and review timestamps.
- Maintain audit history.
- Ensure review actions do not silently modify original responses.
- Provide stable response fixtures and backend tests.

**Person 2 — Frontend responsibilities:**
- Build the review dashboard.
- Display surveys and records awaiting review.
- Display survey completion status and outstanding discrepancies.
- Display respondent-level responses and clarification history.
- Allow marking records as reviewed or requiring further verification.
- Allow adding reviewer notes.
- Display source transcripts and response traceability.
- Develop against fixtures and add frontend tests.

**Shared API contract:**
- Agree on review status transitions, reviewer notes, audit fields, filters and payloads.
- Store the contract in `docs/api-contracts/stage-4.1.md`.

**Acceptance criteria:**
- Reviewers can view consolidated survey data.
- Discrepancies and unresolved clarifications are visible.
- Reviewers can record decisions and notes.
- Review actions are persisted and auditable.
- Original answers and corrections remain traceable.
- Independent and integration tests pass.

**After completion:**
- Test the complete review workflow.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_4.1.md`.
- Set approval to `Pending` and stop for approval.

### Stage 4.2 — End-to-End Testing and MVP Polish

**Feature:** Make the complete browser-based MVP reliable and demonstrable.

**Person 1 — Backend and integration responsibilities:**
- Test survey creation and editing.
- Test respondent and group management.
- Test questionnaire retrieval and validation.
- Test scheduling, due-session detection, cancellation and session state transitions.
- Test browser voice session creation and completion.
- Test extraction, reconciliation, clarification and review APIs.
- Add safe timeouts and retry handling for Sarvam requests.
- Ensure scheduled sessions cannot be initiated twice.
- Ensure secrets are never logged or exposed.
- Verify database migrations and Docker Compose setup.
- Document backend environment variables and deployment instructions.

**Person 2 — Frontend and demonstration responsibilities:**
- Test the complete operator and respondent journeys with Playwright.
- Improve loading, empty, error and success states.
- Add confirmation before destructive actions.
- Ensure browser microphone permissions and audio playback have clear guidance.
- Ensure incoming-session notifications, accept/decline and session completion are understandable.
- Ensure survey, respondent, call and review pages work on desktop and mobile.
- Remove demo-only placeholder data from production paths.
- Prepare a repeatable demonstration using synthetic or explicitly consented test data.
- Document frontend environment variables and run instructions.

**Shared integration responsibilities:**
- Run the full workflow without manually modifying the database.
- Verify the agreed API contracts against the actual frontend and backend.
- Verify that the browser session works without Twilio or a phone number.
- Verify that a respondent can decline or stop participation.
- Verify transcript-to-response traceability.
- Fix integration defects jointly without changing ownership boundaries unnecessarily.

**Acceptance criteria:**
- A survey can be created and configured.
- Respondents can be registered and optionally grouped.
- A browser survey session can be scheduled.
- An incoming-session notification appears while the respondent application is open.
- The respondent can accept or decline the session.
- The AI conducts the configured voice questionnaire in the browser.
- Responses can be extracted and stored against the correct respondents and questions.
- Configured inconsistencies can be detected with supporting evidence.
- Clarification can be requested through a browser follow-up session.
- A reviewer can review consolidated records.
- The full workflow can be demonstrated without Twilio, a phone number or manual database changes.

**After completion:**
- Run the complete backend, frontend and end-to-end test suites.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_4.2.md`.
- Produce the final MVP completion report.
- Set approval to `Pending` and stop for final approval.

---

# 3. Important Business and AI Rules

The following rules are mandatory throughout implementation:

1. The voice agent must follow the configured questionnaire.
2. The LLM must not invent survey questions or fabricate responses.
3. A response must be associated with the correct survey, respondent and question.
4. Every extracted response must retain its source browser session and transcript.
5. Original responses must never be silently overwritten.
6. Reconciliation must be explainable and evidence-based.
7. A discrepancy does not automatically mean an answer is incorrect.
8. Majority responses must not automatically be treated as correct.
9. Independent respondents must not be assumed to have matching answers.
10. Human reviewers remain responsible for verification.
11. The voice agent must disclose that it is AI and explain the survey purpose.
12. Respondents must be able to decline participation or stop the conversation.
13. Only synthetic or explicitly consented test data may be used in the MVP.
14. Personal information must be handled securely.
15. API keys and secrets must never be exposed in frontend code.
16. Survey-specific behaviour must be configurable rather than hardcoded.
17. Browser microphone access must be requested only when needed and explained clearly.
18. The MVP must not depend on Twilio, telephone numbers, telecom webhooks or phone-call media streams.
19. Browser session scheduling is not a guarantee that a respondent will be notified when the application is closed.
20. A missed or declined browser session must remain visible with an accurate status; it must not be marked completed.

---

# 4. Independent Team Development and API Contract Rules

The project is developed by two people. Each stage must be structured so both people can implement their assigned work independently.

## Ownership

**Person 1 — Backend**
- FastAPI routes and schemas.
- SQLAlchemy models and Alembic migrations.
- Business logic and service layer.
- Database access and validation.
- Backend integrations and tests.
- API documentation and fixtures.

**Person 2 — Frontend**
- React pages and components.
- Routing, layouts and user interactions.
- API client functions and frontend state.
- Loading, empty, success and error states.
- Responsive UI and accessibility.
- Vitest and Playwright tests.

## Required workflow before each stage

1. Read the current stage and inspect the existing codebase.
2. Agree on the API contract before implementation.
3. Write the contract to `docs/api-contracts/stage-{n}.md`.
4. Include endpoint, HTTP method, request example, response example, error format and relevant status values.
5. Agree on shared data fixtures and stable identifiers.
6. Confirm file ownership and avoid simultaneous edits to the same files.
7. Person 1 implements against the agreed contract and tests the API independently.
8. Person 2 implements against the contract and mock fixtures without waiting for the backend.
9. Each person reports completion and test results separately.
10. Integrate the two parts and run end-to-end tests.
11. Resolve contract mismatches before declaring the stage complete.

## Independence requirements

- Frontend development must not require a running backend when using the agreed fixtures.
- Backend development must not require the frontend to be complete.
- Neither person may silently change the agreed API contract.
- If a contract change is necessary, document it and inform the other person before implementation.
- Keep backend and frontend changes in separate folders or clearly separated modules.
- Shared database or architecture changes require agreement.
- Use mock implementations only in tests or explicit development/demo paths; do not silently use mock data in real application paths.
- A person may review the other person's work but should not block their own assigned implementation on that review.

## Stage completion and approval

A stage is complete only when:
- Person 1's assigned backend criteria pass.
- Person 2's assigned frontend criteria pass.
- API contract conformance is verified.
- Integration tests pass.
- Documentation is updated.
- Known limitations are recorded.

Successful tests do not equal user approval. Set the stage approval to `Pending` and stop until the user explicitly approves the next stage.

---

# 5. Agent Instructions and Stage Approval Process

These instructions apply to every AI coding agent working on this project.

## Before implementing a stage

1. Read `BUILD_PLAN.md` completely.
2. Read `docs/architecture.md`.
3. Read `docs/decision.md`.
4. Read the relevant `docs/api-contracts/stage-{n}.md`, if it exists.
5. Inspect the existing codebase and identify the latest completed stage.
6. Confirm which person owns the requested work.
7. Identify dependencies and confirm that the work can proceed independently.
8. Ask questions if a requirement or API contract is ambiguous.
9. Do not silently change approved architecture or another person's ownership.

## During implementation

- Implement only the currently requested stage and assigned responsibilities.
- Follow the agreed API contract.
- Do not implement future-stage features.
- Do not unnecessarily refactor unrelated code.
- Follow existing project conventions.
- Write tests alongside the feature.
- Do not introduce dependencies without justification.
- Do not use mock data in real application paths.
- Never expose API keys in frontend code.
- Do not reintroduce Twilio as an MVP dependency.
- Keep Sarvam integrations behind replaceable service interfaces.
- Keep browser voice-session logic separate from questionnaire and response business logic.

## After completing a stage

The responsible person or agent must:

1. Run relevant backend or frontend tests.
2. Check the feature independently using the agreed API contract or fixtures.
3. Review changed files.
4. Update `docs/decision.md` with actual implementation decisions.
5. Create or update `docs/stage_workflow_{n}.md`.
6. Report implementation summary and ownership.
7. Report database migrations and API changes.
8. Report tests and their results.
9. List known limitations and unresolved issues.
10. Set approval status to `Pending`.
11. Stop and wait for explicit user approval.

## Stage workflow documentation

Create one document for each completed stage:

`docs/stage_workflow_{n}.md`

Examples:
- `docs/stage_workflow_1.1.md`
- `docs/stage_workflow_2.3.md`
- `docs/stage_workflow_2.5.md`
- `docs/stage_workflow_3.1.md`

Requirements:
1. Document each implemented feature as a numbered, step-by-step workflow.
2. Use short, simple sentences.
3. Explain the actual execution order: entry point, data fetching, processing, transformation, storage/response and frontend display.
4. Include actual endpoints, function names and component names where useful.
5. Use numbered points for workflow steps.
6. Avoid lengthy theory and unnecessary paragraphs.
7. Document only functionality implemented in the current stage.
8. Describe actual code behaviour, not planned behaviour.
9. Identify which work was completed by Person 1 and Person 2.

## decision.md rules

- Append actual implementation decisions; do not rewrite previous stage records.
- Record reasons, alternatives, deviations, migrations, APIs, frontend changes, dependencies, tests and limitations.
- Record the Twilio removal under Stage 2.5 as a new decision. Do not erase historical Stage 2.4 implementation records.
- Only the user may mark a stage Approved or Rejected.
- A passing test suite is not user approval.

## User approval protocol

The agent must not:
- Start the next stage automatically.
- Implement multiple stages in one request.
- Interpret successful tests as approval.
- Interpret silence or a change of discussion as approval.
- Continue because the current implementation is complete.

The next stage begins only after explicit user approval.

---

# 6. Out of Scope for the MVP

Do not build these features:

- Government-specific integrations.
- Aadhaar verification or government database access.
- Automatic submission of official records.
- Police reporting or fraud detection.
- Voiceprint identification.
- Advanced analytics and business intelligence.
- Complex drag-and-drop questionnaire builder.
- Multi-tenant enterprise administration.
- Advanced organisation hierarchy and permissions.
- Native mobile application.
- Kafka, Kubernetes or microservices.
- Graph database.
- Model training or fine-tuning.
- Production-scale call campaigns.
- Twilio or other telephone/telephony integrations.
- Operating-system push notifications as a requirement for the initial demo.

Focus on demonstrating the core survey creation, browser voice collection, structured response, reconciliation and review workflow.

---

# 7. MVP Definition of Done

The MVP is complete when this demonstration works:

1. Create a survey.
2. Configure its questionnaire.
3. Register multiple respondents.
4. Optionally organise respondents into a group.
5. Schedule a browser survey session.
6. Display an incoming-session notification in the respondent's open browser application.
7. Allow the respondent to accept or decline.
8. Conduct a multilingual browser voice conversation using the configured questions.
9. Store the conversation and transcript.
10. Extract structured responses.
11. Store responses against the correct respondents and questions.
12. Collect additional responses.
13. Detect an intentionally introduced inconsistency where reconciliation is configured.
14. Request clarification through a browser follow-up session.
15. Display consolidated survey records and discrepancy evidence.
16. Allow a reviewer to review the records.

**The most important success criterion is whether the platform can reduce the effort required to collect, organise and produce accurate, reviewable survey data.**

---

# 8. Implementation Order

| Phase | Stage | Feature | Person 1 | Person 2 |
|---|---|---|---|---|
| 1 | 1.1 | Project setup | Backend foundation | Frontend foundation |
| 1 | 1.2 | Survey management | Survey APIs and database | Survey UI |
| 1 | 1.3 | Respondents and groups | Respondent/group APIs | Respondent/group UI |
| 2 | 2.1 | Questionnaire management | Questionnaire data and APIs | Questionnaire preview |
| 2 | 2.2 | Call scheduling and history | Scheduling and session APIs | Scheduling and history UI |
| 2 | 2.3 | Browser voice conversation | Voice session and Sarvam pipeline | Browser voice interface |
| 2 | 2.4 | Twilio phone integration (historical implementation) | Previously implemented telephony backend | Previously implemented test-call UI |
| 2 | 2.5 | Remove Twilio and finalise browser call workflow | Twilio cleanup, session APIs and scheduler | Incoming notification, accept/decline and browser session UI |
| 3 | 3.1 | Structured response extraction | Extraction, validation and response APIs | Response and transcript UI |
| 3 | 3.2 | Response reconciliation | Reconciliation engine and APIs | Discrepancy UI |
| 3 | 3.3 | Clarification and browser follow-up | Clarification logic and session APIs | Clarification and follow-up UI |
| 4 | 4.1 | Survey review dashboard | Review APIs and audit history | Review dashboard |
| 4 | 4.2 | End-to-end testing and polish | Backend testing and deployment | Frontend testing and demo polish |

**Start with the next unapproved stage only. Do not implement subsequent stages until the user approves the current stage.**
