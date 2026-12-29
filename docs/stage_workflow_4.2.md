# Stage 4.2 MVP verification workflow

## Local stack

1. Install Docker Desktop and start it.
2. Copy `backend/.env.example` to `backend/.env` if using live Sarvam speech. Set `SARVAM_API_KEY` in that backend file.
3. Run `docker compose up --build` from the repository root.
4. Open `http://localhost:5173`. The backend runs migrations before starting.
5. Keep the local services private. The MVP has no operator authentication.

## Synthetic demonstration

1. Run `python scripts/seed_demo.py` from the repository root.
2. Open the two printed respondent links and keep the pages open until the sessions become available.
3. Accept or decline a session. Use the text fallback for a provider-free demonstration.
4. For live speech, enable the microphone after accepting and allow browser audio playback. Use localhost or HTTPS.
5. Enter different ages for the two synthetic respondents and confirm each answer.
6. Open the survey's Reconciliation tab, create a clarification and schedule its follow-up.
7. Share the follow-up link, complete the targeted question and refresh the results.
8. Open Review, inspect responses and transcripts, then save a decision and note.
9. Run the seeder again for fresh invitations. It reuses the synthetic survey, people and comparison rule.

## Automated checks

1. Run the backend suite in the Docker backend with `docker compose exec -T backend python -m pytest -q`.
2. In `frontend/`, run `npm ci`, `npm test` and `npm run build`.
3. Install Chromium with `npx playwright install chromium`.
4. Start the disposable stack with `docker compose -f compose.e2e.yml -p survey-stage42 up --build -d --wait`.
5. In `frontend/`, run `npm run test:e2e`.
6. Stop the disposable stack with `docker compose -f compose.e2e.yml -p survey-stage42 down`. Its database uses temporary memory storage.
7. The browser suite uses synthetic text turns and disables Sarvam. It checks the live API, PostgreSQL migrations, browser invitations, clarification and review.

## Configuration and safeguards

1. `DATABASE_URL` and `FRONTEND_ORIGIN` configure the backend connection and CORS.
2. `SARVAM_API_KEY` stays on the backend. Never place it in a `VITE_` variable.
3. `VITE_API_BASE_URL` selects the frontend API origin. `VITE_USE_MOCK_RESPONSES` enables fixtures for local UI development.
4. `E2E_FRONTEND_URL` and `E2E_API_URL` override the disposable test endpoints.
5. Provider requests have bounded timeouts. Connection failures and rate limits receive one retry. Read timeouts are not retried.
6. Invitation URLs are bearer credentials. Share them only with the intended respondent and keep traces private.
7. Browser notifications require an open invitation page and permission. Stopped, declined and cancelled sessions remain visible in history.

## Deployment boundaries

1. The Compose files use development servers and loopback port bindings. Keep them on a trusted local machine.
2. Before any shared deployment, add operator authentication and authorization, TLS, access logging redaction and a data retention policy.
3. Supply backend secrets through the deployment secret store. Use a private PostgreSQL connection and back up data before migrations.
4. Run Alembic migrations as a controlled release step. Serve the built frontend from a static host and configure its API origin and backend CORS origin.
5. The browser requires localhost or HTTPS for microphone access. Share invitation links through a trusted channel.
