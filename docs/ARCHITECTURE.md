# Architecture — AI Survey Platform

## 1. Purpose and Architecture Principles

The AI Survey Platform is a generic, multilingual survey application. Operators create surveys and questionnaires, schedule browser-based voice sessions, collect respondent answers, convert conversations into structured records, identify configured inconsistencies and send records for human review.

The initial MVP uses browser-based voice sessions. It does not require telephone calls, Twilio, phone numbers or telecom webhooks.

Architecture principles:

1. Keep survey and questionnaire logic independent of voice providers.
2. Keep Sarvam integrations behind replaceable service interfaces.
3. Keep browser session transport separate from survey business logic.
4. Use deterministic application logic for question progression and reconciliation.
5. Preserve transcripts and source traceability for extracted responses.
6. Keep frontend and backend independently developable through stable API contracts.
7. Use PostgreSQL as the source of truth.
8. Use synthetic or explicitly consented test data in the MVP.
9. Keep human review in the final workflow.

---

## 2. Technology Stack

### Frontend

- React
- JavaScript
- Vite
- React Router
- Axios
- Tailwind CSS
- TanStack Query (optional)

### Backend

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- Pydantic
- Alembic
- APScheduler
- HTTPX

### Voice and AI

- Sarvam Saaras v4 — Speech-to-Text
- Sarvam Bulbul v4 Flash — Text-to-Speech
- Sarvam 105B Conversations — LLM
- Browser microphone and audio playback APIs
- WebSocket — real-time browser/backend communication

Pipecat may be used as an orchestration layer if the existing implementation requires it. It is not mandatory if the current voice-session service already handles the required pipeline reliably.

### External integrations

- Sarvam AI services, accessed through backend adapters.
- No Twilio integration in the MVP.
- No telephone calling, phone-number collection for call delivery, media-stream webhooks or telecom callbacks in the MVP.

### Testing and Development

- Docker Compose
- Pytest
- Vitest
- Playwright
- ngrok (for exposing local browser/backend endpoints during testing when required)
- Git

Redis, Celery and S3 are not required for the initial MVP.

---

## 3. High-Level Architecture

The platform contains the following components.

### 3.1 React Frontend

Responsibilities:

- Survey management.
- Respondent and group management.
- Questionnaire preview and configuration.
- Browser session scheduling.
- Incoming browser session notification.
- Accepting or declining a session.
- Microphone permission and audio interaction.
- Conversation status and transcript display.
- Response review.
- Reconciliation and clarification views.

### 3.2 FastAPI Backend

Responsibilities:

- REST APIs.
- WebSocket communication.
- Business logic and validation.
- Survey, respondent and questionnaire management.
- Session scheduling and lifecycle.
- Voice-session orchestration.
- Response extraction.
- Reconciliation.
- Clarification and review services.

### 3.3 PostgreSQL Database

Stores:

- Surveys.
- Respondents and respondent groups.
- Group membership.
- Questionnaires and questions.
- Browser call sessions.
- Conversation messages and transcripts.
- Structured responses.
- Reconciliation results.
- Clarification requests.
- Review records.
- Audit events.

### 3.4 Scheduler

Responsibilities:

- Find scheduled browser sessions that are due.
- Mark eligible sessions as ready for respondent notification.
- Prevent duplicate session notifications or session starts.
- Track missed, declined, accepted, active, completed and failed states.
- Keep scheduling separate from actual browser connection.

The scheduler does not place a telephone call. It makes a scheduled session available to the respondent's browser application.

### 3.5 Browser Session Service

Responsibilities:

- Create and manage browser voice sessions.
- Notify the respondent when a session is ready while the application is open.
- Handle accept and decline actions.
- Establish an authenticated WebSocket session.
- Coordinate audio input, transcription, LLM response generation and speech output.
- Track session state and timestamps.
- Persist conversation messages.
- Handle disconnects, timeouts and respondent stop requests.

Browser notifications in the MVP are in-app notifications. If the respondent has closed the application, the session remains pending or missed according to its configured expiry policy. Operating-system push notifications are out of scope.

### 3.6 Voice and AI Service Layer

Responsibilities:

- Convert respondent audio into text using Saaras.
- Send conversation context and permitted instructions to Sarvam 105B.
- Convert generated text into speech using Bulbul.
- Maintain language and conversation context.
- Return audio and text to the browser.
- Handle provider errors and timeouts.

The LLM may phrase conversational transitions and clarification prompts, but deterministic backend logic controls which configured question is asked next. The LLM must not invent questionnaire questions.

### 3.7 Response Extraction

Responsibilities:

- Convert stored conversation messages into structured answers.
- Map answers to configured question identifiers.
- Validate values against question response types and rules.
- Preserve original transcript and extracted value.
- Track missing, uncertain and unconfirmed information.

### 3.8 Reconciliation Engine

Responsibilities:

- Compare responses only when configured by the survey or question.
- Identify missing or conflicting information.
- Preserve references to source responses.
- Create clarification requests when appropriate.
- Never assume that the majority response is correct.

### 3.9 Review Service

Responsibilities:

- Present consolidated survey responses.
- Show reconciliation evidence.
- Display unresolved clarification requests.
- Record reviewer decisions and notes.
- Preserve audit history.

---

## 4. High-Level Design (HLD)

```mermaid
flowchart TB
    subgraph Frontend["React Frontend"]
        A[Dashboard]
        B[Survey Management]
        C[Respondent Management]
        D[Questionnaire Management]
        E[Session Scheduling]
        F[Incoming Session and Voice UI]
        G[Response Review]
    end

    subgraph Backend["FastAPI Backend"]
        H[Survey Service]
        I[Respondent Service]
        J[Questionnaire Service]
        K[Scheduling Service]
        L[Browser Session Service]
        M[Voice Orchestrator]
        N[Response Extraction]
        O[Reconciliation Engine]
        P[Clarification Service]
        Q[Review Service]
    end

    subgraph Database["PostgreSQL"]
        R[(Surveys)]
        S[(Respondents and Groups)]
        T[(Questionnaires and Questions)]
        U[(Call Sessions)]
        V[(Conversation Messages)]
        W[(Responses)]
        X[(Reconciliation Results)]
        Y[(Clarification Requests)]
        Z[(Review Records and Audit Events)]
    end

    subgraph AI["Sarvam AI Services"]
        AA[Saaras v4 STT]
        AB[105B Conversations LLM]
        AC[Bulbul v4 Flash TTS]
    end

    A --> H
    B --> H
    C --> I
    D --> J
    E --> K
    F <--> L
    G --> Q

    H --> R
    I --> S
    J --> T
    K --> U
    L --> U
    L --> V
    M --> V
    N --> W
    O --> X
    P --> Y
    Q --> Z

    H --> J
    J --> K
    K --> L
    L --> M

    M <--> AA
    M <--> AB
    M <--> AC

    M --> N
    N --> O
    O --> P
    P --> L
    W --> Q
    X --> Q
    Y --> Q
```

---

## 5. End-to-End Workflow

```mermaid
flowchart TD
    A[Create Survey] --> B[Configure Questionnaire]
    B --> C[Register Respondents]
    C --> D[Optionally Organise Respondents into Groups]
    D --> E[Configure Language and Session Preferences]
    E --> F[Schedule Browser Survey Session]

    F --> G[Scheduler Finds Due Session]
    G --> H[Session Becomes Available in Respondent Browser]
    H --> I[Show Incoming Session Notification]
    I --> J{Respondent Accepts?}

    J -->|No| K[Record Declined or Missed Status]
    J -->|Yes| L[Request Microphone Permission]
    L --> M[Connect Browser Voice Session]
    M --> N[AI Discloses Purpose and Requests Consent]
    N --> O[Ask Configured Question]
    O --> P[Capture Respondent Audio]
    P --> Q[Speech-to-Text]
    Q --> R[Store Conversation Message]
    R --> S{More Questions?}
    S -->|Yes| O
    S -->|No| T[Complete Session]

    T --> U[Extract Structured Responses]
    U --> V[Validate and Store Responses]
    V --> W{Reconciliation Configured?}
    W -->|No| AA[Prepare Survey Response Record]
    W -->|Yes| X[Compare Configured Responses]
    X --> Y{Missing or Conflicting Information?}
    Y -->|Yes| Z[Create Clarification Request]
    Z --> AB[Schedule Browser Follow-Up Session]
    AB --> AC[Collect Clarification]
    AC --> AD[Update Structured Responses]
    AD --> AA
    Y -->|No| AA
    AA --> AE[Human Review]
    AE --> AF[Final Reviewed Survey Records]
```

---

## 6. Browser Voice Session Design

### 6.1 Session lifecycle

Suggested session states:

- `scheduled`
- `ready`
- `notified`
- `accepted`
- `declined`
- `in_progress`
- `completed`
- `missed`
- `failed`
- `cancelled`

State transitions must be validated by the backend. The frontend must not independently mark a session completed.

### 6.2 Respondent experience

1. The operator schedules a session for a respondent.
2. The scheduler identifies the due session.
3. The backend makes the session available to the respondent's open application.
4. The frontend displays an incoming survey-session notification.
5. The respondent accepts or declines.
6. If accepted, the frontend requests microphone permission.
7. The frontend establishes an authenticated WebSocket connection.
8. The voice agent introduces itself and explains the survey.
9. The respondent gives consent before survey questions begin.
10. The agent asks configured questions in order.
11. The respondent answers through the microphone.
12. The browser sends audio to the backend voice service.
13. The backend uses Saaras for transcription, Sarvam 105B for conversational generation where required, and Bulbul for speech output.
14. The backend stores messages and session state.
15. The session ends when the questionnaire is complete or the respondent stops.

### 6.3 Notification limitations

- The MVP supports in-app notifications while the respondent application is open.
- A closed browser or application is not guaranteed to receive a notification.
- A session that is not accepted before expiry must be marked missed or remain pending according to the configured policy.
- Operating-system push notifications and background notification delivery are future enhancements, not MVP requirements.

### 6.4 Audio and transport

- Use browser microphone permissions only after the respondent accepts the session.
- Use WebSocket for real-time communication between the browser and FastAPI.
- Keep audio transport and AI provider calls behind backend service interfaces.
- Handle microphone denial, network disconnection, provider timeout and respondent stop actions.
- Do not expose Sarvam API keys in the browser.
- Do not store raw audio unless explicitly required and consented to; store transcripts and relevant metadata by default.

---

## 7. Service Interfaces

External providers must not be called directly from business logic.

Suggested interfaces:

### Speech-to-Text

```python
class SpeechToTextProvider:
    async def transcribe(self, audio, language=None):
        ...
```

### Text-to-Speech

```python
class TextToSpeechProvider:
    async def synthesize(self, text, language=None, speaker=None):
        ...
```

### Language Model

```python
class ConversationModel:
    async def generate(self, messages, instructions):
        ...
```

### Voice Session Transport

```python
class VoiceSessionTransport:
    async def create_session(self, session_id):
        ...

    async def accept_session(self, session_id, respondent_id):
        ...

    async def close_session(self, session_id, reason=None):
        ...
```

These are interface examples, not mandatory exact function signatures. Follow the existing codebase if equivalent abstractions already exist.

---

## 8. Suggested Backend API Boundaries

Exact routes must be finalised in the stage-specific API contracts before implementation.

### Surveys

- `POST /api/surveys`
- `GET /api/surveys`
- `GET /api/surveys/{id}`
- `PATCH /api/surveys/{id}`
- `DELETE /api/surveys/{id}`

### Respondents and groups

- `POST /api/surveys/{id}/respondents`
- `GET /api/surveys/{id}/respondents`
- `PATCH /api/respondents/{id}`
- `DELETE /api/respondents/{id}`
- `POST /api/surveys/{id}/groups`
- `GET /api/surveys/{id}/groups`
- `POST /api/groups/{id}/respondents`
- `GET /api/groups/{id}/respondents`

### Questionnaires

- `GET /api/surveys/{id}/questionnaire`
- `GET /api/questionnaires/{id}`

### Browser sessions

- `POST /api/calls`
- `GET /api/calls`
- `GET /api/calls/{id}`
- `POST /api/calls/{id}/cancel`
- `POST /api/calls/{id}/accept`
- `POST /api/calls/{id}/decline`
- Authenticated WebSocket endpoint for the active browser voice session.

The exact WebSocket path and message protocol must be documented in the Stage 2.5 or relevant voice-session API contract.

### Responses

- Survey response listing and response detail endpoints.
- Response correction/confirmation endpoints, if required by the review workflow.

### Reconciliation

- Reconciliation result listing and detail endpoints.
- Recalculation endpoint, if required.

### Clarification

- Clarification creation, listing, detail, scheduling and resolution endpoints.

### Review

- `GET /api/reviews`
- `GET /api/reviews/{survey_id}`
- `PATCH /api/reviews/{survey_id}`

---

## 9. Project Structure

```text
ai-survey-platform/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   │   ├── dashboard/
│   │   │   ├── surveys/
│   │   │   ├── respondents/
│   │   │   ├── questionnaires/
│   │   │   ├── calls/
│   │   │   └── review/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   └── routes/
│   ├── public/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── surveys/
│   │   │   ├── respondents/
│   │   │   ├── questionnaires/
│   │   │   ├── calls/
│   │   │   ├── voice/
│   │   │   ├── extraction/
│   │   │   ├── reconciliation/
│   │   │   └── review/
│   │   ├── integrations/
│   │   │   └── sarvam/
│   │   ├── scheduler/
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
│
├── docs/
│   ├── api-contracts/
│   ├── stage_workflow_*.md
│   ├── decision.md
│   └── architecture.md
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 10. Database Design

### Core tables

| Table | Purpose |
|---|---|
| `surveys` | Survey details, configuration and status. |
| `respondents` | Respondent details and contact information. |
| `respondent_groups` | Optional respondent grouping. |
| `respondent_group_members` | Maps respondents to groups. |
| `questionnaires` | Questionnaires associated with surveys. |
| `questions` | Question text, type, order and validation rules. |
| `call_sessions` | Scheduled and completed browser voice sessions. |
| `conversation_messages` | Conversation messages and transcripts. |
| `responses` | Structured answers linked to respondents and questions. |
| `reconciliation_results` | Configured response comparisons and outcomes. |
| `clarification_requests` | Missing or conflicting information requiring clarification. |
| `review_records` | Human review status, decisions and updates. |
| `audit_events` | Important platform activities and changes. |

### Call session model changes

The session model must represent a browser session rather than a telephone call.

Suggested fields:

- `id`
- `survey_id`
- `respondent_id` (nullable for group-level sessions where applicable)
- `respondent_group_id` (nullable)
- `call_type`
- `scheduled_at`
- `status`
- `session_channel` (for example, `browser`)
- `created_at`
- `ready_at`
- `notified_at`
- `accepted_at`
- `started_at`
- `completed_at`
- `failure_reason`
- `expires_at` (optional)

Remove Twilio-specific fields such as `provider_call_id` and telephone-provider state fields if they are no longer used. Before dropping existing columns, inspect current migrations and data, create a safe migration and preserve any historical information required by the application.

### Database relationships

- A survey can have multiple questionnaires.
- A survey can have multiple respondents.
- A survey can optionally organise respondents into groups.
- A questionnaire contains multiple questions.
- A respondent can have multiple browser call sessions.
- A browser call session can contain multiple conversation messages.
- A respondent can have multiple structured responses.
- Reconciliation results reference the responses being compared.
- Clarification requests can be associated with responses or reconciliation results.
- Review records are associated with relevant survey responses.

---

## 11. Important Architectural Rules

1. The platform must support independent respondents as well as optional respondent groups.
2. Reconciliation must be configurable at the survey or question level.
3. Independent respondents must not automatically be assumed to share the same answers.
4. A conflicting response does not automatically mean that a respondent provided false information.
5. The system must not treat majority responses as automatically correct.
6. Human review must remain part of the final review process.
7. AI-generated answers and extracted information must retain traceability to their source conversation.
8. Sarvam integrations must remain replaceable through service interfaces.
9. Respondents must be informed that they are interacting with an AI system and must be able to decline or stop participation.
10. The initial platform must use synthetic or explicitly consented test data.
11. The platform must not claim official government authorisation or integration.
12. The MVP must use browser-based voice sessions and must not require Twilio or telephone calling.
13. The backend controls session state transitions; frontend state is only a display of backend state.
14. A browser session notification is not proof that the respondent saw or accepted it.
15. The LLM must not control questionnaire progression or invent configured questions.
16. API contracts must be agreed and documented before parallel frontend/backend implementation.
17. The frontend and backend must be independently testable using fixtures and API contracts.

---

## 12. Independent Frontend and Backend Development

The two-person team works in parallel with explicit ownership.

### Person 1 — Backend ownership

- FastAPI routes and schemas.
- SQLAlchemy models and Alembic migrations.
- Business services and validation.
- Scheduler and browser session lifecycle.
- Sarvam service adapters.
- Response extraction and reconciliation.
- Clarification and review APIs.
- Pytest and backend integration tests.

### Person 2 — Frontend ownership

- React pages and components.
- Navigation and layouts.
- Survey and respondent interfaces.
- Questionnaire preview.
- Session scheduling and incoming-session notification.
- Browser microphone and audio interface.
- Response, discrepancy, clarification and review screens.
- Vitest and Playwright tests.

### API contract-first process

For each stage:

1. Agree on endpoints, methods, payloads, response schemas, errors and status values.
2. Save the contract in `docs/api-contracts/stage-{n}.md`.
3. Create example JSON fixtures.
4. Person 1 implements and tests the backend independently.
5. Person 2 implements and tests the frontend against fixtures.
6. Integrate only after both sides satisfy their independent criteria.
7. Run end-to-end tests and resolve contract mismatches.
8. Record implementation decisions and wait for user approval.

Neither person should need the other's unfinished implementation to make progress.

---

## 13. Environment Variables

Use backend environment variables for database and Sarvam credentials. Never expose secrets in frontend environment variables.

Example backend configuration:

```env
DATABASE_URL=
SARVAM_API_KEY=
SARVAM_STT_MODEL=
SARVAM_TTS_MODEL=
SARVAM_LLM_MODEL=
FRONTEND_ORIGIN=
```

The exact names and model identifiers must match the implemented SDK/API configuration. Keep `.env.example` free of real credentials.

Frontend configuration should contain only public application settings, such as the backend base URL. Do not place Sarvam credentials in Vite-exposed variables.

---

## 14. Out of Scope for the Initial MVP

- Twilio and telephone integrations.
- Outbound phone calls and telecom webhooks.
- Operating-system push notifications.
- Native mobile application.
- Government-specific integrations.
- Aadhaar verification or government database access.
- Automatic submission of official records.
- Police reporting or fraud detection.
- Voiceprint identification.
- Advanced analytics and business intelligence.
- Complex drag-and-drop questionnaire builder.
- Multi-tenant enterprise administration.
- Advanced organisation hierarchy and permissions.
- Kafka, Kubernetes or microservices.
- Graph database.
- Model training or fine-tuning.
- Production-scale survey campaigns.

These features may be considered after the browser-based MVP is complete and approved.
