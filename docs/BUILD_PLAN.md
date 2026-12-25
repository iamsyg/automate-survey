
# CensusVoice — MVP Build Plan

## 1. What are we building?

CensusVoice is an AI-powered, multilingual household information collection and reconciliation platform.

It uses an AI voice agent to contact household members, collect information through natural conversations, convert their responses into structured records, and compare responses from multiple members of the same household.

When information is missing or contradictory, the system identifies the discrepancy and requests clarification. An enumerator or administrator can review the consolidated household record and decide what needs verification.

### Core problem being solved

Household surveys require significant field effort. Enumerators may encounter unavailable respondents, repeat interactions, incomplete information and inconsistencies between answers provided by different household members.

CensusVoice aims to reduce this operational burden through automated voice-based collection and household-level response reconciliation.

### Example use case

Consider a household with three members:

- Swayam
- Father
- Mother

The system calls the primary respondent and collects the initial household information.

It then contacts other members when necessary. Each response is linked to the appropriate household member.

For example:
- Swayam reports that the household has three members.
- Father also reports three members.
- Mother reports four members.

CensusVoice identifies the inconsistency, requests clarification and marks the household for review if it remains unresolved.

The system does not independently decide which answer is correct. The enumerator reviews the evidence and verifies the final record.

### MVP objective

Build a working application that demonstrates this complete workflow:

1. Create a household.
2. Add household members and their relationships.
3. Schedule and initiate voice calls.
4. Conduct a conversational survey.
5. Extract structured answers.
6. Store answers against individual household members.
7. Reconcile answers across members.
8. Identify unresolved discrepancies.
9. Allow an enumerator to review the consolidated record.

**The MVP uses synthetic household data. It is not an official Census application and must not claim government authorisation or access to government databases.**



# 2. Implementation Phases and Stages

Each stage implements exactly one feature or tightly related vertical slice.

A stage must include its frontend, backend, database changes, API integration and tests wherever applicable.

The agent must not start the next stage until the user explicitly approves the completed stage.

## PHASE 1 — Application Foundation and Household Management

**Goal:** Build the basic application and manage household information.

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
- Stop and request approval.

### Stage 1.2 — Household Management

**Feature:** Create, view, edit and delete households.

Backend implementation:
- Create the `households` SQLAlchemy model.
- Fields:
  - id
  - household_reference
  - primary_contact_name
  - phone_number
  - preferred_language
  - address (synthetic demo address)
  - status
  - created_at
  - updated_at
- Add Pydantic schemas.
- Create CRUD APIs:
  - `POST /api/households`
  - `GET /api/households`
  - `GET /api/households/{id}`
  - `PATCH /api/households/{id}`
  - `DELETE /api/households/{id}`
- Add pagination and basic search.
- Generate Alembic migration.

Frontend implementation:
- Build household listing page.
- Display household reference, primary contact, phone number, language and status.
- Build create-household form.
- Build edit-household form.
- Build household detail page.
- Add form validation.
- Add loading, empty and error states.
- Connect all forms to the backend.

Acceptance criteria:
- A user can create a household.
- The household appears in the listing.
- The user can view and edit household information.
- Deleting a household follows safe database relationship rules.
- Refreshing the page preserves the data.

After completion:
- Test all CRUD operations.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 1.3 — Household Members and Relationships

**Feature:** Add members to households and define relationships.

Backend implementation:
- Create `household_members` model.
- Fields:
  - id
  - household_id
  - full_name
  - age (optional synthetic field)
  - gender (optional)
  - phone_number (optional)
  - preferred_language
  - is_primary_respondent
  - created_at
- Create a separate `relationships` model:
  - id
  - household_id
  - from_member_id
  - to_member_id
  - relationship_type
- Add APIs:
  - `POST /api/households/{id}/members`
  - `GET /api/households/{id}/members`
  - `PATCH /api/members/{id}`
  - `DELETE /api/members/{id}`
  - `POST /api/households/{id}/relationships`
  - `GET /api/households/{id}/relationships`
- Validate that relationship members belong to the same household.
- Prevent duplicate or invalid relationships.
- Generate migrations.

Frontend implementation:
- Add a members section to household details.
- Build add-member form.
- Build edit-member form.
- Display household members.
- Add relationship selection.
- Display a simple relationship list or family tree.
- Allow setting the primary respondent.
- Allow assigning individual phone numbers.

Acceptance criteria:
- A household can contain multiple members.
- Relationships are linked to the correct members.
- Members cannot accidentally be assigned to another household through a relationship.
- A primary respondent can be selected.

After completion:
- Test household-member CRUD.
- Update `docs/decision.md`.
- Stop for approval.

---

## PHASE 2 — Call Management and Voice Agent

**Goal:** Enable the application to schedule calls and collect information through voice interactions.

### Stage 2.1 — Survey Questionnaire Management

**Feature:** Define the questionnaire that the voice agent will follow.

Backend implementation:
- Create a questionnaire configuration.
- Support a fixed set of demo questions.
- Each question should contain:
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
- Define a fixed household questionnaire for the MVP.
- Define a member-specific questionnaire.
- Expose APIs:
  - `GET /api/questionnaire`
  - `GET /api/questionnaire/{id}`

Frontend implementation:
- Create a questionnaire preview page.
- Display household-level and member-level questions.
- Display question type and validation rules.
- Do not implement a complex questionnaire builder.
- Keep the questionnaire fixed and configurable through backend data.

Acceptance criteria:
- The application can retrieve the questionnaire.
- Questions are ordered correctly.
- Each question has a valid response type.
- The questionnaire can distinguish household-level and member-level questions.

After completion:
- Test questionnaire retrieval and validation.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 2.2 — Call Scheduling and Call History

**Feature:** Schedule household and individual member calls.

Backend implementation:
- Create `call_sessions` model.
- Fields:
  - id
  - household_id
  - member_id (nullable for household-level calls)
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
- Select household.
- Select household or individual member.
- Choose call type.
- Select date and time.
- Display scheduled calls.
- Display call status.
- Add cancellation functionality.
- Add call history to household details.

Acceptance criteria:
- A call can be scheduled.
- A scheduled call is persisted.
- The scheduler detects due calls.
- The mock provider updates call status.
- Duplicate calls are not initiated by repeated scheduler execution.

After completion:
- Test scheduling, cancellation and status transitions.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 2.3 — Browser-Based Voice Conversation

**Feature:** Implement a working voice conversation without depending on real phone calls.

This stage is important because it allows voice functionality to be developed and tested before telephony integration.

Backend implementation:
- Create a voice session service.
- Implement WebSocket communication between React and FastAPI.
- Integrate Sarvam STT, LLM and TTS.
- Use the official Sarvam SDK or supported APIs.
- Implement a conversation state machine:
  - INITIAL_GREETING
  - LANGUAGE_SELECTION
  - CONSENT
  - QUESTIONNAIRE
  - ANSWER_CONFIRMATION
  - COMPLETED
- Use a fixed questionnaire.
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
- Show the current conversation status.
- Play generated audio.
- Display errors and connection status.

Acceptance criteria:
- The user can start a browser-based voice conversation.
- The AI asks the predefined questions.
- The user responds through a microphone.
- Responses are transcribed and processed.
- The AI speaks the next question.
- The conversation stops at completion.
- The application does not require Twilio.

After completion:
- Test Hindi and English first.
- Test at least one Hinglish conversation.
- Update `docs/decision.md`.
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
- Add a test-call action to household details.
- Allow a test call to an explicitly consented test number.
- Display call status and call duration.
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
- Stop for approval.

---

## PHASE 3 — Structured Data Collection and Reconciliation

**Goal:** Turn voice conversations into reliable household records.

### Stage 3.1 — Structured Response Extraction

**Feature:** Convert conversation answers into structured database records.

Backend implementation:
- Create `responses` model.
- Fields:
  - id
  - household_id
  - member_id (nullable for household-level responses)
  - call_session_id
  - question_key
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
- Add a responses section to household details.
- Display collected answers.
- Show which member provided each response.
- Display the original transcript.
- Display extracted values.
- Highlight unconfirmed answers.
- Allow an authorised reviewer to correct a response.

Acceptance criteria:
- Responses are stored against the correct household and member.
- Each response references its source call.
- Extracted values follow the questionnaire schema.
- Original transcripts remain available.
- Corrections preserve the previous value and history.

After completion:
- Test extraction using sample conversations.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 3.2 — Cross-Member Household Reconciliation

**Feature:** Compare responses from multiple household members.

This is the most important feature of CensusVoice.

Backend implementation:
- Create `reconciliation_results` model.
- Fields:
  - id
  - household_id
  - question_key
  - status
  - compared_values (JSONB)
  - explanation
  - created_at
  - updated_at
- Implement a deterministic reconciliation service.
- Compare responses belonging to the same household.
- Support these statuses:
  - consistent
  - needs_clarification
  - incomplete
  - human_review
- Compare household-level answers across members.
- Identify missing responses.
- Identify conflicting values.
- Link every discrepancy to the source responses.
- Recalculate reconciliation results when a response is corrected or confirmed.

Example:

| Member | Reported household size |
| ------ | ----------------------: |
| Swayam |                       3 |
| Father |                       3 |
| Mother |                       4 |

Expected result:

- Status: needs_clarification
- Reason: Conflicting household-size responses.
- Evidence: Three source responses.
- Suggested action: Ask the respondents to clarify.

Important rules:
- Do not treat every difference as fraud.
- Do not assume that the majority response is correct.
- Do not use an LLM as the sole reconciliation engine.
- Do not match members solely by their names.
- Preserve the original answers.

Frontend implementation:
- Add a reconciliation section to household details.
- Display questions with inconsistent answers.
- Display each member's response.
- Display the reason for the discrepancy.
- Use clear status indicators.
- Add a filter for unresolved discrepancies.

Acceptance criteria:
- Consistent responses are marked correctly.
- Conflicting responses are identified.
- Missing responses are identified.
- The system provides evidence for every discrepancy.
- A response correction triggers reconciliation again.

After completion:
- Test consistent, conflicting and incomplete scenarios.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 3.3 — Clarification and Follow-Up Calls

**Feature:** Request clarification when a discrepancy is detected.

Backend implementation:
- Create clarification records linked to reconciliation results.
- Identify the member or members who need to be contacted.
- Generate a targeted clarification question using a predefined template.
- Schedule a follow-up call.
- Link the follow-up call to the original reconciliation result.
- Update the reconciliation status after new responses arrive.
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
- Stop for approval.

---

## PHASE 4 — Enumerator Review and MVP Completion

**Goal:** Deliver the complete household collection and review workflow.

### Stage 4.1 — Enumerator Review Dashboard

**Feature:** Review consolidated household records.

Backend implementation:
- Create a review service.
- Expose:
  - `GET /api/reviews`
  - `GET /api/reviews/{household_id}`
  - `PATCH /api/reviews/{household_id}`
- Support review statuses:
  - pending
  - reviewed
  - needs_verification
- Store reviewer notes.
- Store review timestamps.
- Maintain an audit history.
- Ensure the review action does not silently modify original responses.

Frontend implementation:
- Build a review dashboard.
- Display households awaiting review.
- Display household completion status.
- Display outstanding discrepancies.
- Display member-level responses.
- Display clarification history.
- Allow marking a record as reviewed.
- Allow marking a record as requiring further verification.
- Allow adding reviewer notes.

Acceptance criteria:
- The reviewer can view consolidated household data.
- Discrepancies are clearly visible.
- The reviewer can record a decision.
- Review actions are persisted.
- Previous responses and corrections remain auditable.

After completion:
- Test the entire review workflow.
- Update `docs/decision.md`.
- Stop for approval.

### Stage 4.2 — End-to-End Testing and MVP Polish

**Feature:** Make the complete MVP reliable and demonstrable.

Backend implementation:
- Add tests for the complete workflow.
- Test household creation and member relationships.
- Test call scheduling.
- Test voice session completion.
- Test structured extraction.
- Test reconciliation.
- Test clarification.
- Test review status transitions.
- Add error handling for failed Sarvam and Twilio requests.
- Add request timeouts and safe retries.
- Validate all external webhook requests.
- Ensure secrets are never logged.

Frontend implementation:
- Add proper loading and error states.
- Improve empty states.
- Add confirmation before destructive actions.
- Ensure household and call pages work on desktop and mobile.
- Improve navigation and review workflow.
- Ensure no demo-only placeholder data is shown as real data.

Deployment:
- Complete Docker Compose configuration.
- Document environment variables.
- Add database migration instructions.
- Add local development instructions.
- Add deployment instructions.

Acceptance criteria:
- A complete synthetic household can be created.
- Multiple members can be added.
- A household call can be conducted.
- Additional member calls can be conducted.
- Responses can be extracted and stored.
- Conflicting answers can be detected.
- Clarification can be requested.
- An enumerator can review the final record.
- The entire workflow can be demonstrated without manually modifying the database.

After completion:
- Run the complete test suite.
- Update `docs/decision.md`.
- Produce the final MVP completion report.
- Stop and wait for final approval.

---

# 3. Important Business and AI Rules

The following rules are mandatory throughout implementation:

1. The voice agent must follow the configured questionnaire.
2. The LLM must not invent survey questions or fabricate responses.
3. A response must be associated with the correct household and member.
4. Every extracted response must retain its source call and transcript.
5. Original responses must never be silently overwritten.
6. Reconciliation must be explainable and evidence-based.
7. A discrepancy does not automatically mean an answer is incorrect.
8. Family agreement is not proof of identity.
9. Human reviewers remain responsible for verification.
10. The system must never claim to be an official Census service without authorisation.
11. Only synthetic or explicitly consented test data may be used in the MVP.
12. No Aadhaar database integration, police reporting or automatic official Census submission is part of this MVP.

---

# 4. Agent Instructions and Stage Approval Process

These instructions apply to every AI coding agent working on this project.

## Before implementing a stage

1. Read `BUILD_PLAN.md` completely.
2. Read `decision.md`.
3. Inspect the existing codebase.
4. Identify the current completed stage.
5. Read the implementation requirements for the requested stage.
6. Check whether any existing architectural decisions affect the implementation.

### Ask questions before implementation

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

## During implementation

- Implement only the currently requested stage.
- Implement frontend and backend together.
- Do not implement future-stage features.
- Do not unnecessarily refactor unrelated code.
- Follow existing project conventions.
- Write tests alongside the feature.
- Do not introduce dependencies without justification.
- Do not use mock data in production paths.
- Mock external services only when the stage explicitly requires it.
- Never expose API keys in frontend code.
- Do not silently change previous architectural decisions.

## After completing a stage

The agent must:

1. Run relevant backend tests.
2. Run relevant frontend tests.
3. Check that the feature works end-to-end.
4. Review changed files.
5. Update `docs/decision.md`.
6. Report the implementation summary.
7. Report database migrations and API changes.
8. Report tests and their results.
9. List known limitations and unresolved issues.
10. Stop and wait for explicit user approval.

### decision.md format

After every completed stage, append a decision record using this format:

```markdown
## Stage 1.2 — Household Management

**Status:** Completed / Pending Approval

### Feature Implemented
Summary of the implemented feature.

### Architecture Decisions
- Decision:
- Reason:
- Alternatives considered:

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

### Approval
- User approval: Pending / Approved / Rejected
- Date:
```

Do not mark a stage as approved unless the user explicitly approves it.

Do not modify previous decision records. Append a new record for each stage.

## User approval protocol

The user controls progression.

The agent must not:
- Start the next stage automatically.
- Implement multiple stages in one request.
- Interpret a successful test run as user approval.
- Continue to another stage just because the current implementation is complete.

The next stage begins only after explicit user approval.

---

# 5. Out of Scope for the MVP

Do not build these features:

- Aadhaar verification or government database access.
- Direct Census app integration.
- Automatic submission of official Census records.
- Police reporting or fraud detection.
- Voiceprint identification.
- Advanced analytics and reporting.
- Complex questionnaire builder.
- Multi-tenant government administration.
- Supervisor hierarchy and district-level management.
- Mobile application.
- Kafka, Kubernetes or microservices.
- Graph database.
- Model training or fine-tuning.
- Production-scale call campaigns.

Focus on demonstrating the core household collection and reconciliation workflow.

---

# 6. MVP Definition of Done

The MVP is complete when the following demonstration works:

1. Create a synthetic household.
2. Add three household members.
3. Define their relationships.
4. Schedule a household-level call.
5. Conduct the voice conversation.
6. Extract household-level responses.
7. Schedule individual follow-up calls when needed.
8. Collect additional member responses.
9. Consolidate all responses into one household record.
10. Detect an intentionally introduced inconsistency.
11. Request clarification.
12. Display the final household record and discrepancy evidence.
13. Allow an enumerator to review the record.

**The most important success criterion is not the number of calls automated. It is whether CensusVoice can reduce the effort required to produce an accurate, reviewable household record.**

---

# 7. Implementation Order

| Phase | Stage | Feature                        |
| ----- | ----- | ------------------------------ |
| 1     | 1.1   | Project setup                  |
| 1     | 1.2   | Household management           |
| 1     | 1.3   | Members and relationships      |
| 2     | 2.1   | Questionnaire                  |
| 2     | 2.2   | Call scheduling and history    |
| 2     | 2.3   | Browser voice conversation     |
| 2     | 2.4   | Twilio phone integration       |
| 3     | 3.1   | Structured response extraction |
| 3     | 3.2   | Household reconciliation       |
| 3     | 3.3   | Clarification and follow-up    |
| 4     | 4.1   | Enumerator review dashboard    |
| 4     | 4.2   | End-to-end testing and polish  |

**Start with Stage 1.1 only. Do not implement any subsequent stage until the user approves the current stage.**
