# MVP completion report

## Scope

1. Survey creation and editing, fixed questionnaire retrieval, respondent registration and grouping are available.
2. Browser invitations support scheduling, acceptance, decline and stopping. Phone numbers are optional.
3. Structured responses link to source sessions and transcripts.
4. Explicit comparison rules surface discrepancies. Clarifications use targeted browser follow-ups.
5. Review decisions and notes are recorded in survey and record audit history.

## Demonstration

1. Start the local stack with `docker compose up --build`.
2. Run `python scripts/seed_demo.py` for synthetic invitations.
3. Follow `docs/stage_workflow_4.2.md` to collect answers, request clarification and record a review.

## Limitations

1. Live speech requires a valid Sarvam key, microphone permission and a supported browser. Text fallback works without a provider key.
2. Browser notifications require the invitation page to remain open.
3. The local MVP has no operator authentication. Do not expose it publicly without access controls and TLS.
4. Reviewer names are self-reported. Production identity, retention and consent governance require further work.
5. The MVP uses a fixed backend questionnaire. A questionnaire builder is outside this stage.

## Verification

1. Backend pytest completed with 41 passing tests.
2. Frontend Vitest completed with 2 passing tests. TypeScript and the Vite production build passed.
3. Playwright completed with 2 passing Chromium tests, including the browser-only workflow and mobile navigation.
4. The disposable PostgreSQL stack applied migrations from an empty database through `0012_browser_session_polish`.
5. The synthetic demo seeder ran against the isolated stack. Live Sarvam speech and microphone hardware were not verified.

## Approval

1. Stage 4.2 approval is pending user review.
