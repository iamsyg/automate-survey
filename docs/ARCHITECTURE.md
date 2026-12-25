# 1. Technology Stack

## Frontend

| Technology     | Purpose                       |
| -------------- | ----------------------------- |
| React          | Application UI                |
| JavaScript     | Frontend language             |
| React Router   | Page navigation               |
| Axios          | Backend API communication     |
| Tailwind CSS   | Styling                       |
| TanStack Query | API data fetching and caching |

TanStack Query is optional, but useful for managing server state.

## Backend

| Technology  | Purpose                           |
| ----------- | --------------------------------- |
| Python      | Backend language                  |
| FastAPI     | REST APIs and WebSocket endpoints |
| SQLAlchemy  | Database ORM                      |
| PostgreSQL  | Persistent data storage           |
| Pydantic    | Request and response validation   |
| Alembic     | Database migrations               |
| APScheduler | Scheduled call execution          |
| HTTPX       | External API communication        |

## Voice and AI

| Technology                | Purpose                         |
| ------------------------- | ------------------------------- |
| Sarvam Saaras v4          | Speech-to-text                  |
| Sarvam Bulbul v4 Flash    | Text-to-speech                  |
| Sarvam 105B Conversations | Conversational reasoning        |
| Pipecat                   | Real-time voice pipeline        |
| Twilio                    | Phone calls and media streaming |

Keep Sarvam and Twilio behind separate service interfaces so that either provider can be replaced later.

## Development and Testing

| Technology     | Purpose                                         |
| -------------- | ----------------------------------------------- |
| Docker Compose | Local development environment                   |
| Pytest         | Backend testing                                 |
| Vitest         | Frontend testing                                |
| Playwright     | End-to-end testing                              |
| ngrok          | Expose local WebSocket endpoints during testing |
| Git            | Version control                                 |

## Additional infrastructure

- Redis: Not required for the initial MVP.
- Celery: Not required; use APScheduler for the initial single-instance scheduler.
- S3-compatible storage: Not required initially. Add it only if recordings or audio files need to be retained.
- Logging: Python logging with structured logs.
- Environment configuration: `.env` files.

---

# 2. High-Level Architecture

## System components

1. React frontend: Household management, call management and enumerator review.
2. FastAPI backend: Business logic, REST APIs and WebSocket endpoints.
3. PostgreSQL: Households, members, calls, responses and reconciliation results.
4. Scheduler: Finds scheduled calls and initiates them.
5. Telephony service: Connects the application to phone calls.
6. Voice agent: Handles the live conversation.
7. Sarvam AI: Speech recognition, response generation and speech synthesis.
8. Reconciliation engine: Compares household members' responses.
9. Review interface: Presents the consolidated information to the enumerator.

## High-Level Design (HLD)

```mermaid
flowchart TB
    subgraph FRONTEND["React Frontend"]
        A["Dashboard"]
        B["Household Management"]
        C["Call Management"]
        D["Enumerator Review"]
    end

    subgraph BACKEND["FastAPI Backend"]
        E["REST API"]
        F["Household Service"]
        G["Call Scheduling Service"]
        H["Voice Agent Orchestrator"]
        I["Response Extraction Service"]
        J["Reconciliation Engine"]
        K["Review Service"]
    end

    subgraph DATABASE["PostgreSQL"]
        L[("Households")]
        M[("Members and Relationships")]
        N[("Call Sessions")]
        O[("Responses")]
        P[("Reconciliation Results")]
    end

    subgraph EXTERNAL["External Services"]
        Q["Twilio Telephony"]
        R["Sarvam Saaras STT"]
        S["Sarvam 105B LLM"]
        T["Sarvam Bulbul TTS"]
    end

    A --> E
    B --> E
    C --> E
    D --> E

    E --> F
    E --> G
    E --> K

    F --> L
    F --> M

    G --> N
    G --> Q

    Q <-->|"Audio / Media Streams"| H
    H <--> R
    H <--> S
    H <--> T

    H --> I
    I --> O

    O --> J
    J --> P
    K --> P

    F --> M
```

---

## End-to-end workflow

```mermaid
flowchart TD
    A["Create Household"] --> B["Add Household Members"]
    B --> C["Set Preferred Language and Contact"]
    C --> D["Schedule Household Call"]
    D --> E["Initial Voice Interaction"]
    E --> F["Collect Primary Respondent Answers"]
    F --> G{"Need Other Members?"}
    G -->|Yes| H["Schedule Individual Follow-up Calls"]
    H --> I["Collect Additional Answers"]
    I --> J["Store Structured Responses"]
    G -->|No| J
    J --> K["Reconcile Household Responses"]
    K --> L{"Inconsistencies?"}
    L -->|Yes| M["Request Clarification"]
    M --> K
    L -->|No| N["Generate Consolidated Record"]
    N --> O["Enumerator Review"]
    O --> P["Mark Reviewed or Needs Verification"]
```

---

# 3. Project Structure

Use a monorepo with a React frontend and FastAPI backend.

```text
censusvoice/
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── features/
│   │   │   ├── dashboard/
│   │   │   ├── households/
│   │   │   ├── members/
│   │   │   ├── calls/
│   │   │   └── review/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── routes/
│   │   └── main.jsx
│   ├── package.json
│   └── .env.example
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── household/
│   │   │   ├── calls/
│   │   │   ├── voice/
│   │   │   ├── extraction/
│   │   │   └── reconciliation/
│   │   ├── integrations/
│   │   │   ├── sarvam/
│   │   │   └── twilio/
│   │   ├── websocket/
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
├── docs/
│   ├── BUILD_PLAN.md
│   ├── decision.md
│   └── architecture.md
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

---

# 4. Database Design Overview

The MVP should use PostgreSQL with relational tables.

| Table                  | Responsibility                     |
| ---------------------- | ---------------------------------- |
| households             | Household information              |
| household_members      | Individual household members       |
| relationships          | Relationships between members      |
| questionnaires         | Questionnaire definitions          |
| questions              | Individual survey questions        |
| call_sessions          | Scheduled and completed calls      |
| conversation_messages  | Conversation transcript and turns  |
| responses              | Extracted structured answers       |
| reconciliation_results | Comparison and discrepancy results |
| clarification_requests | Follow-up clarification requests   |
| review_records         | Enumerator review decisions        |
| audit_events           | Important changes and actions      |

Use UUID primary keys.

Use JSONB only where flexible structured values are necessary, such as extracted answers and comparison evidence. Keep relationships and core entities relational.

Do not introduce a graph database for this MVP.

---