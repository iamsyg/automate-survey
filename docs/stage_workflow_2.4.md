# Stage 2.4 — Twilio Phone Calling Workflow

## Schedule and Dispatch a Call

1. The operator schedules a call from the Calls page or starts a test call from a respondent row.
2. `POST /api/calls` validates that the respondent or group belongs to the survey and stores a scheduled `CallSession`.
3. The scheduler claims due sessions once and selects the Twilio provider when Twilio credentials are configured.
4. Respondent calls use the registered phone number. Group calls use the group's primary respondent contact.
5. `twilio_client.initiate_call()` calls Twilio's Programmable Voice API with the public voice and status callback URLs and a 15-second request timeout.
6. Twilio 429 responses are retried up to two times. Ambiguous transport errors and other response codes are not retried because a repeated create-call request could place a duplicate call.

## Connect the Call to the Voice Agent

1. Twilio posts to `POST /api/twilio/voice/{call_id}` when the call is answered.
2. The backend validates `X-Twilio-Signature` against the configured public URL and request parameters.
3. The endpoint returns TwiML using `<Connect><Stream>` for a bidirectional Media Stream.
4. TwiML includes a per-call HMAC token. The media-stream endpoint validates the token before creating a voice session.
5. The voice session stores its `call_session_id`; migration `0006_call_voice_session_link` adds this nullable link.
6. The agent greeting is stored in the conversation transcript and sent to Twilio as paced 20 ms, 8 kHz µ-law frames.
7. The stream buffers incoming µ-law frames until 800 ms of silence marks the end of an utterance, converts the audio to WAV, and calls the shared Sarvam voice state machine.
8. Generated Sarvam audio is converted using the WAV's actual sample rate, converted to µ-law, paced, and returned over the bidirectional stream.
9. A 400 ms minimum utterance length filters brief noise. A 15 second maximum buffer prevents a continuously active stream from growing without limit.

## Track Status and Show the Result

1. `POST /api/twilio/status/{call_id}` validates Twilio's signature and maps ringing, answered, completed, busy, no-answer, rejected, cancelled and failed events to call statuses.
2. Terminal call statuses are not overwritten by late non-terminal callbacks.
3. The call API derives `duration_seconds` from the connected and completed timestamps.
4. Call history displays provider, status, failure reason and duration.
5. `GET /api/calls/{call_id}/transcript` returns the linked voice-session messages; call history displays the transcript when requested.

## Place an Explicitly Consented Test Call

1. The operator selects **Test call** beside an active respondent and confirms the respondent agreed to receive the call.
2. The frontend creates a scheduled call with a short dispatch buffer and posts its ID to `POST /api/twilio/test-call` with `consent_confirmed: true`.
3. The backend uses the respondent's registered number, rejects inactive or group targets, and initiates the call only when all Twilio settings are configured.
4. The endpoint changes the call status before contacting Twilio so the scheduler cannot initiate the same call.
5. Trial accounts may call only Twilio-verified destination numbers. Twilio's India voice restrictions also apply; calls to Indian numbers require an international, non-Indian caller ID.

## Verification and Limitations

1. Python source compilation, frontend TypeScript compilation, and `git diff --check` pass.
2. Automated tests and a live call with a permitted Twilio destination were not run during this implementation.
3. Live provider verification and user approval remain pending.
