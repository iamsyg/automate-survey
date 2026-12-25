# Architecture — AI Survey Platform

## 1. Technology Stack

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
- Pipecat — Voice pipeline orchestration
- Twilio — Phone calling

Sarvam and Twilio integrations must remain behind replaceable service interfaces.

### Testing and Development
- Docker Compose
- Pytest
- Vitest
- Playwright
- ngrok
- Git

Redis, Celery, and S3 are not required for the initial MVP.

---

## 2. High-Level Architecture

The platform consists of the following components:

1. **React Frontend**
   - Survey management
   - Respondent management
   - Questionnaire configuration
   - Call scheduling and monitoring
   - Response review

2. **FastAPI Backend**
   - Business logic
   - REST APIs
   - WebSocket communication
   - Survey and respondent management
   - Voice session orchestration

3. **PostgreSQL Database**
   - Surveys
   - Respondents and respondent groups
   - Questionnaires and questions
   - Call sessions
   - Conversation messages
   - Structured responses
   - Reconciliation results
   - Clarification requests
   - Review records

4. **Scheduler**
   - Manages scheduled survey calls
   - Identifies pending calls
   - Triggers eligible call sessions
   - Tracks call execution status

5. **Telephony Integration**
   - Initiates outbound phone calls through Twilio
   - Handles call status and callbacks
   - Connects respondents to the voice agent

6. **Voice Agent**
   - Conducts conversations with respondents
   - Follows configured questionnaires
   - Handles respondent answers
   - Requests clarification when required

7. **Sarvam AI Services**
   - Converts speech into text
   - Generates conversational responses
   - Converts generated text into speech

8. **Response Extraction**
   - Converts conversation data into structured answers
   - Maps answers to configured questions
   - Tracks missing or uncertain information

9. **Reconciliation Engine**
   - Compares responses only where survey configuration requires it
   - Identifies missing or conflicting information
   - Creates clarification requests when necessary

10. **Review Interface**
    - Displays collected responses
    - Shows reconciliation results
    - Highlights unresolved information
    - Allows human reviewers to examine and update records

---

## 3. High-Level Design (HLD)

```mermaid
flowchart TB
    subgraph Frontend["React Frontend"]
        A[Dashboard]
        B[Survey Management]
        C[Respondent Management]
        D[Call Management]
        E[Response Review]
    end

    subgraph Backend["FastAPI Backend"]
        F[Survey Service]
        G[Respondent Service]
        H[Questionnaire Service]
        I[Call Scheduling Service]
        J[Voice Agent Orchestrator]
        K[Response Extraction]
        L[Reconciliation Engine]
        M[Review Service]
    end

    subgraph Database["PostgreSQL Database"]
        N[(Surveys)]
        O[(Respondents and Groups)]
        P[(Questionnaires and Questions)]
        Q[(Call Sessions)]
        R[(Conversation Messages)]
        S[(Responses)]
        T[(Reconciliation Results)]
        U[(Clarification Requests)]
        V[(Review Records)]
    end

    subgraph External["External Services"]
        W[Twilio]
        X[Sarvam Saaras STT]
        Y[Sarvam 105B LLM]
        Z[Sarvam Bulbul TTS]
    end

    A --> F
    B --> F
    C --> G
    D --> I
    E --> M

    F --> N
    G --> O
    H --> P
    I --> Q
    J --> R
    K --> S
    L --> T
    L --> U
    M --> V

    F --> H
    G --> H
    H --> I
    I --> J

    J --> W
    W --> X
    X --> Y
    Y --> Z
    Z --> W

    J --> K
    K --> L
    L --> M

    K --> R
    K --> P
    L --> S
    M --> S
```

---

## 4. End-to-End Workflow

```mermaid
flowchart TD
    A[Create Survey] --> B[Configure Questionnaire]
    B --> C[Register Respondents]
    C --> D[Optionally Organise Respondents into Groups]
    D --> E[Configure Survey Language and Calling Preferences]
    E --> F[Schedule Survey Calls]

    F --> G[Scheduler Identifies Pending Calls]
    G --> H[Initiate Browser or Phone Call]
    H --> I[AI Voice Agent Starts Conversation]

    I --> J[Ask Configured Questions]
    J --> K[Receive Respondent Answers]
    K --> L[Convert Speech into Text]
    L --> M[Store Conversation Messages]

    M --> N[Extract Structured Responses]
    N --> O[Validate and Store Responses]

    O --> P{Reconciliation Configured?}
    P -->|No| S[Prepare Survey Response Record]
    P -->|Yes| Q[Compare Configured Responses]

    Q --> R{Missing or Conflicting Information?}
    R -->|Yes| T[Create Clarification Request]
    T --> U[Schedule Follow-up or Request Clarification]
    U --> V[Update Structured Responses]
    V --> S

    R -->|No| S
    S --> W[Human Review]
    W --> X[Final Reviewed Survey Records]
```

---

## 5. Project Structure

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
│   │   │   ├── sarvam/
│   │   │   └── twilio/
│   │   ├── scheduler/
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
│
├── docs/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 6. Database Design

### Core Tables

| Table                      | Purpose                                                            |
| -------------------------- | ------------------------------------------------------------------ |
| `surveys`                  | Stores survey details, configuration, and status.                  |
| `respondents`              | Stores respondent details and contact information.                 |
| `respondent_groups`        | Organises respondents into optional groups.                        |
| `respondent_group_members` | Maps respondents to groups.                                        |
| `questionnaires`           | Stores questionnaires associated with surveys.                     |
| `questions`                | Stores questions, types, order, and validation rules.              |
| `call_sessions`            | Tracks individual survey call sessions.                            |
| `conversation_messages`    | Stores conversation messages and transcripts.                      |
| `responses`                | Stores structured answers linked to respondents and questions.     |
| `reconciliation_results`   | Stores configured response comparisons and their outcomes.         |
| `clarification_requests`   | Tracks missing or conflicting information requiring clarification. |
| `review_records`           | Stores human review status, decisions, and updates.                |
| `audit_events`             | Tracks important platform activities and changes.                  |

### Database Relationships

- A survey can have multiple questionnaires.
- A survey can have multiple respondents.
- A survey can optionally organise respondents into groups.
- A questionnaire contains multiple questions.
- A respondent can have multiple call sessions.
- A call session can contain multiple conversation messages.
- A respondent can have multiple structured responses.
- Reconciliation results reference the responses being compared.
- Clarification requests can be associated with responses or reconciliation results.
- Review records are associated with the relevant survey responses.

---

## 7. Important Architectural Rules

1. The platform must support independent respondents as well as optional respondent groups.
2. Reconciliation must be configurable at the survey or question level.
3. Independent respondents must not automatically be assumed to share the same answers.
4. A conflicting response does not automatically mean that a respondent provided false information.
5. The system must not treat majority responses as automatically correct.
6. Human review must remain part of the final review process.
7. AI-generated answers and extracted information must retain traceability to their source conversation.
8. Voice and telephony providers must remain replaceable through service interfaces.
9. Respondents must be informed that they are interacting with an AI system and must be able to decline or stop participation.
10. The initial platform must use synthetic or explicitly consented test data.
11. The platform must not claim official government authorisation or integration.
12. Outbound phone calling must be enabled only after validating applicable calling regulations and provider requirements.