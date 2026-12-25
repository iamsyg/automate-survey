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

---

## PHASE 3 — Structured Data Collection and Reconciliation

**Goal:** Convert voice conversations into structured survey records and identify inconsistencies where applicable.

### Stage 3.1 — Structured Response Extraction

**Feature:** Convert conversation answers into structured database records.

Backend implementation:
- Create `responses` model.
- Fields:
  - id
  - survey_id
  - respondent_id
  - respondent_group_id (nullable)
  - call_session_id
  - question_id
  - raw_transcript
  - extracted_value (JSONB)
  - confirmed_value (JSONB, nullable)
  - confidence_score (nullable)
  - source
  - created_at
- Extract answers according to the questionnaire schema.
- Use Sarvam LLM structured output where supported.
- Validate extracted values using Pydantic.
- Use deterministic rules for numeric and choice fields.
- Preserve the original transcript.
- Do not silently overwrite responses.
- Record respondent-confirmed corrections separately.

Frontend implementation:
- Add a responses section to survey details.
- Display collected answers.
- Show which respondent provided each response.
- Display the original transcript.
- Display extracted values.
- Highlight unconfirmed answers.
- Allow an authorised reviewer to correct a response.

Acceptance criteria:
- Responses are stored against the correct survey and respondent.
- Each response references its source call and question.
- Extracted values follow the questionnaire schema.
- Original transcripts remain available.
- Corrections preserve previous values and history.

After completion:
- Test extraction using sample conversations.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.1.md`.
- Stop for approval.

### Stage 3.2 — Response Reconciliation

**Feature:** Compare relevant responses and identify inconsistencies.

Backend implementation:
- Create `reconciliation_results` model.
- Fields:
  - id
  - survey_id
  - respondent_group_id (nullable)
  - question_id
  - status
  - compared_values (JSONB)
  - explanation
  - created_at
  - updated_at
- Implement a deterministic reconciliation service.
- Compare responses according to configured reconciliation rules.
- Support these statuses:
  - consistent
  - needs_clarification
  - incomplete
  - human_review
- Identify missing responses.
- Identify conflicting values.
- Link every discrepancy to its source responses.
- Support comparisons across respondents in a group.
- Support comparisons across independent respondents when explicitly configured.
- Recalculate reconciliation results when a response is corrected or confirmed.

Example:

| Respondent   | Reported number |
| ------------ | --------------: |
| Respondent A |               3 |
| Respondent B |               3 |
| Respondent C |               4 |

Expected result:
- Status: needs_clarification
- Reason: Conflicting responses.
- Evidence: Three source responses.
- Suggested action: Ask respondents to clarify.

Important rules:
- Do not treat every difference as fraud.
- Do not assume that the majority response is correct.
- Do not use an LLM as the sole reconciliation engine.
- Do not match respondents solely by their names.
- Preserve original answers.
- Only compare questions that are configured for reconciliation.
- Do not assume independent respondents should agree.

Frontend implementation:
- Add a reconciliation section to survey details.
- Display questions with inconsistent answers.
- Display each respondent's response.
- Display the reason for the discrepancy.
- Use clear status indicators.
- Add a filter for unresolved discrepancies.

Acceptance criteria:
- Consistent responses are marked correctly.
- Conflicting responses are identified.
- Missing responses are identified.
- The system provides evidence for every discrepancy.
- A response correction triggers reconciliation again.
- Reconciliation follows survey-specific rules.

After completion:
- Test consistent, conflicting and incomplete scenarios.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.2.md`.
- Stop for approval.

### Stage 3.3 — Clarification and Follow-Up Calls

**Feature:** Request clarification when a discrepancy or incomplete response is detected.

Backend implementation:
- Create clarification records linked to reconciliation results.
- Identify the respondent or respondents who need to be contacted.
- Generate a targeted clarification question using a predefined template.
- Schedule a follow-up call.
- Link the follow-up call to the original reconciliation result.
- Update reconciliation status after new responses arrive.
- Prevent repeated clarification calls for already resolved issues.

Frontend implementation:
- Add a clarification action to discrepancy records.
- Allow the reviewer to select the respondent.
- Display the proposed clarification question.
- Allow scheduling a follow-up call.
- Display clarification history.
- Display whether the discrepancy has been resolved.

Acceptance criteria:
- A discrepancy can generate a clarification request.
- A follow-up call can be scheduled.
- New responses are linked to the original issue.
- Resolved discrepancies are updated.
- Unresolved discrepancies remain available for human review.

After completion:
- Test the full clarification workflow.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_3.3.md`.
- Stop for approval.

---

## PHASE 4 — Review and MVP Completion

**Goal:** Deliver a complete survey collection, reconciliation and review workflow.

### Stage 4.1 — Survey Review Dashboard

**Feature:** Review consolidated survey records.

Backend implementation:
- Create a review service.
- Expose:
  - `GET /api/reviews`
  - `GET /api/reviews/{survey_id}`
  - `PATCH /api/reviews/{survey_id}`
- Support review statuses:
  - pending
  - reviewed
  - needs_verification
- Store reviewer notes.
- Store review timestamps.
- Maintain an audit history.
- Ensure review actions do not silently modify original responses.

Frontend implementation:
- Build a review dashboard.
- Display surveys and records awaiting review.
- Display survey completion status.
- Display outstanding discrepancies.
- Display respondent-level responses.
- Display clarification history.
- Allow marking a record as reviewed.
- Allow marking a record as requiring further verification.
- Allow adding reviewer notes.

Acceptance criteria:
- The reviewer can view consolidated survey data.
- Discrepancies are clearly visible.
- The reviewer can record a decision.
- Review actions are persisted.
- Previous responses and corrections remain auditable.

After completion:
- Test the entire review workflow.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_4.1.md`.
- Stop for approval.

### Stage 4.2 — End-to-End Testing and MVP Polish

**Feature:** Make the complete MVP reliable and demonstrable.

Backend implementation:
- Add tests for the complete workflow.
- Test survey creation.
- Test respondent registration and group relationships.
- Test questionnaire configuration.
- Test call scheduling.
- Test voice session completion.
- Test structured extraction.
- Test reconciliation.
- Test clarification.
- Test review status transitions.
- Add error handling for failed Sarvam and Twilio requests.
- Add request timeouts and safe retries.
- Validate external webhook requests.
- Ensure secrets are never logged.

Frontend implementation:
- Add proper loading and error states.
- Improve empty states.
- Add confirmation before destructive actions.
- Ensure survey and call pages work on desktop and mobile.
- Improve navigation and review workflow.
- Ensure no demo-only placeholder data is shown as real data.

Deployment:
- Complete Docker Compose configuration.
- Document environment variables.
- Add database migration instructions.
- Add local development instructions.
- Add deployment instructions.

Acceptance criteria:
- A survey can be created.
- Respondents can be registered.
- Respondents can optionally be organised into groups.
- A questionnaire can be configured.
- A voice survey can be conducted.
- Responses can be extracted and stored.
- Conflicting answers can be detected where applicable.
- Clarification can be requested.
- A reviewer can review consolidated records.
- The complete workflow can be demonstrated without manually modifying the database.

After completion:
- Run the complete test suite.
- Update `docs/decision.md`.
- Create `docs/stage_workflow_4.2.md`.
- Produce the final MVP completion report.
- Stop and wait for final approval.

---

# 3. Important Business and AI Rules

The following rules are mandatory throughout implementation:

1. The voice agent must follow the configured questionnaire.
2. The LLM must not invent survey questions or fabricate responses.
3. A response must be associated with the correct survey, respondent and question.
4. Every extracted response must retain its source call and transcript.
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

---

# 4. Agent Instructions and Stage Approval Process

These instructions apply to every AI coding agent working on this project.

## Before Implementing a Stage

1. Read `BUILD_PLAN.md` completely.
2. Read `docs/architecture.md`.
3. Read `docs/decision.md`.
4. Inspect the existing codebase.
5. Identify the current completed stage.
6. Read the implementation requirements for the requested stage.
7. Check whether any existing architectural decisions affect implementation.

### Ask Questions Before Implementation

The agent is encouraged to ask questions if it has:

- Ambiguity about the intended feature.
- Uncertainty about API contracts.
- Multiple reasonable implementation approaches.
- Concerns about security or data integrity.
- Questions about Sarvam or Twilio integration.
- Suggestions that could simplify the MVP.
- Concerns about a dependency or technical limitation.

Do not make major assumptions when a decision would materially affect the architecture or user experience.

If there are no blocking questions, the agent may state its assumptions and proceed.

## During Implementation

- Implement only the currently requested stage.
- Implement frontend and backend together.
- Do not implement future-stage features.
- Do not unnecessarily refactor unrelated code.
- Follow existing project conventions.
- Write tests alongside the feature.
- Do not introduce dependencies without justification.
- Do not use mock data in production paths.
- Mock external services only when appropriate for the stage.
- Never expose API keys in frontend code.
- Do not silently change previous architectural decisions.

## After Completing a Stage

The agent must:

1. Run relevant backend tests.
2. Run relevant frontend tests.
3. Check that the feature works end-to-end.
4. Review changed files.
5. Update `docs/decision.md`.
6. Create or update `docs/stage_workflow_{n}.md`, where `{n}` is the stage number.
7. Report the implementation summary.
8. Report database migrations and API changes.
9. Report tests and their results.
10. List known limitations and unresolved issues.
11. Set approval status to `Pending`.
12. Stop and wait for explicit user approval.

### Stage Workflow Documentation

For every completed stage, create a separate document:

`docs/stage_workflow_{n}.md`

Examples:
- `docs/stage_workflow_1.1.md`
- `docs/stage_workflow_1.2.md`
- `docs/stage_workflow_2.1.md`

Documentation requirements:

1. Document each implemented feature as a numbered, step-by-step workflow.
2. Use short, simple sentences.
3. Explain the actual execution order:
   - API/component entry point.
   - Data fetching.
   - Processing.
   - Transformation.
   - Storage or response.
   - Frontend display, wherever applicable.
4. Include actual API endpoints, function names and component names wherever useful.
5. Use numbered points only for workflow steps.
6. Do not write lengthy paragraphs, unnecessary theory or explanations.
7. Document only functionality implemented in the current stage.
8. Describe actual code behaviour, not planned behaviour.

Example:

```markdown
# Stage 1.2 — Implementation Workflow

## Feature: Survey Management

### Create Survey

- **API:** `POST /api/surveys`

1. Frontend collects survey details.
2. Axios sends the request to the backend.
3. FastAPI receives and validates the request.
4. Pydantic validates the input fields.
5. SQLAlchemy creates a new survey record.
6. PostgreSQL stores the record.
7. Backend returns the created survey.
8. Frontend updates the survey listing.

### Fetch Surveys

- **API:** `GET /api/surveys`

1. Frontend requests the survey listing.
2. FastAPI receives the request.
3. Backend fetches surveys from PostgreSQL.
4. Results are converted into response schemas.
5. Backend returns the survey list.
6. Frontend displays the surveys.
```

### decision.md Format

After every completed stage, append a decision record using this format:

```markdown
## Stage 1.2 — Survey Management

**Status:** Completed / Pending Approval

### Feature Implemented
Summary of the implemented feature.

### Architecture Decisions
- Decision:
- Reason:
- Alternatives considered:

### Deviations from Approved Plan
- Planned approach:
- Actual implementation:
- Reason:
- User approval, if required:

### Database Changes
- New tables:
- Modified tables:
- Migrations:

### API Changes
- Added endpoints:
- Modified endpoints:

### Frontend Changes
- New pages/components:
- Updated components:

### Dependencies Added
- Dependency:
- Reason:

### Testing
- Backend:
- Frontend:
- Integration:
- Result:

### Known Limitations
- Limitation:

### Future Considerations
- Consideration:

### Workflow Documentation
- File: `docs/stage_workflow_1.2.md`
- Status:

### Approval
- User approval: Pending / Approved / Rejected
- Date:
```

Do not mark a stage as approved unless the user explicitly approves it.

Do not modify previous decision records. Append a new record for each stage.

If a stage requires corrections before approval, record those corrections under the existing stage record rather than creating a duplicate stage record.

### User Approval Protocol

The user controls progression.

The agent must not:

- Start the next stage automatically.
- Implement multiple stages in one request.
- Interpret a successful test run as user approval.
- Interpret silence or a change of discussion as approval.
- Continue to another stage just because the current implementation is complete.

The next stage begins only after explicit user approval.

---

# 5. Out of Scope for the MVP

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

Focus on demonstrating the core survey collection, structured response, reconciliation and review workflow.

---

# 6. MVP Definition of Done

The MVP is complete when the following demonstration works:

1. Create a survey.
2. Configure its questionnaire.
3. Register multiple respondents.
4. Optionally organise respondents into a group.
5. Schedule a survey call.
6. Conduct a voice conversation.
7. Extract structured responses.
8. Store responses against the correct respondents and questions.
9. Collect additional responses.
10. Detect an intentionally introduced inconsistency where reconciliation is configured.
11. Request clarification.
12. Display consolidated survey records and discrepancy evidence.
13. Allow a reviewer to review the records.

**The most important success criterion is whether the platform can reduce the effort required to collect, organise and produce accurate, reviewable survey data.**

---

# 7. Implementation Order

| Phase | Stage | Feature                        |
| ----- | ----- | ------------------------------ |
| 1     | 1.1   | Project setup                  |
| 1     | 1.2   | Survey management              |
| 1     | 1.3   | Respondents and groups         |
| 2     | 2.1   | Questionnaire management       |
| 2     | 2.2   | Call scheduling and history    |
| 2     | 2.3   | Browser voice conversation     |
| 2     | 2.4   | Twilio phone integration       |
| 3     | 3.1   | Structured response extraction |
| 3     | 3.2   | Response reconciliation        |
| 3     | 3.3   | Clarification and follow-up    |
| 4     | 4.1   | Survey review dashboard        |
| 4     | 4.2   | End-to-end testing and polish  |

**Start with Stage 1.1 only. Do not implement any subsequent stage until the user approves the current stage.**
