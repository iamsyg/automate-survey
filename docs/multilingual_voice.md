# Multilingual voice surveys

The browser voice survey supports English, Hindi, Bengali, Tamil, Telugu,
Gujarati, Kannada, Malayalam, Marathi, Punjabi and Odia. Respondents can select
a language in the browser or speak its name at the opening prompt. The existing
Hinglish spoken or typed choice remains available.

## Processing

1. Saaras transcribes the respondent's audio in the selected language.
2. For non-English sessions, Mayura translates the transcript to English.
   English sessions bypass translation.
3. The survey state machine and Sarvam 105B use English for question phrasing,
   answer extraction and confirmation.
4. Mayura translates the assistant's reply to the selected language, and Bulbul
   synthesizes it. English replies go directly to Bulbul.

Conversation messages retain the original text and, when applicable, the English
translation. Reviewers can see both in the session transcript. Structured
responses retain the original transcript and use the English text for extraction.
Hinglish uses automatic source detection and code-mixed Hindi output.

Translation and transcription failures leave the turn uncommitted so the
respondent can retry. If speech synthesis fails, the reply remains visible as
text. Translation requests are split at whitespace to respect Mayura's
1,000-character limit.

## Running

Set `SARVAM_API_KEY` in `backend/.env`, then run
`docker compose up --build` from the project root. The backend applies Alembic
migrations on startup, including `0013_message_english_text`.

Live voice and translation require a working Sarvam API key and network access.
Browser microphone access must also be enabled.
