# Stage 2.5 — Browser-Based Scheduled Sessions Workflow

## Schedule and Share an Invitation

1. The operator schedules a session from the Calls page or respondent details.
2. `POST /api/calls` validates the survey target and stores a scheduled `CallSession` with a random invitation token.
3. The UI builds `/respond/{token}` and shows it after scheduling. Call history also lets the operator copy the invitation link.
4. The operator shares the link with the respondent through their chosen channel.

## Make the Session Available

1. The APScheduler job in `app/main.py` calls `process_due_browser_sessions` every five seconds.
2. `process_due_browser_sessions` locks due scheduled rows and changes each status to `available`.
3. The respondent's `RespondentSession` page calls `GET /api/browser-sessions/{token}` every three seconds.
4. The page displays an incoming-session prompt. If the respondent enabled browser notifications, it also displays a browser notification.

## Accept or Decline

1. The respondent selects **Accept session** or **Decline**.
2. `POST /api/browser-sessions/{token}/accept` or `/decline` locks the invitation row and checks that its status is `available`.
3. Accept creates a linked voice session and stores its initial greeting. Decline stores the `declined` status.
4. The invitation page loads the accepted voice session with the same invitation token.

## Conduct the Browser Voice Session

1. `VoiceTest` connects to `WS /api/voice/sessions/{session_id}/ws` with the invitation token.
2. The backend validates the token and changes the call status to `in_progress`.
3. The respondent enables microphone access through the browser prompt, or uses the text response fallback.
4. Audio turns continue through the existing Sarvam speech-to-text, response generation, and text-to-speech flow.
5. The voice session saves transcript messages. Completion or an unexpected disconnect updates the linked call record.
6. The operator can review status, duration, and transcript in call history.

## Database and Provider Removal

1. Alembic migration `0007_browser_scheduled_sessions` adds invitation tokens and replaces provider call fields and telephony statuses.
2. The backend no longer loads Twilio settings, routes, client, or media-stream service.
3. The project keeps `0004_call_sessions` and `0006_call_voice_session_link` as historical migrations; `0007` transitions existing database records to browser-session fields and statuses.

## Verification and Limitations

1. Python compilation, frontend TypeScript compilation, and `git diff --check` are the static checks for this stage.
2. Automated tests, database migration against a live PostgreSQL instance, and a live Sarvam conversation were not run.
3. The operator must share the invitation URL. Browser notifications require a supported browser and respondent permission.
