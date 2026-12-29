"""
Voice conversation service — state machine for browser-based voice sessions.

States:
  INITIAL_GREETING      → greet the user and explain the AI nature
  LANGUAGE_SELECTION    → ask preferred language
  PURPOSE_AND_CONSENT   → explain survey purpose, get consent
  QUESTIONNAIRE         → ask configured questions one by one
  ANSWER_CAPTURE        → waiting for respondent's answer
  ANSWER_CONFIRMATION   → confirm the captured answer
  COMPLETED             → all questions answered, close session

The LLM is used only for natural language generation of question phrasing and
confirmations. Question progression is fully deterministic (application logic).
The LLM cannot invent or skip questions.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.languages import LANGUAGES, resolve_language, speech_language

from app.integrations.sarvam import (
    SarvamConfigurationError,
    SarvamError,
    generate_response,
    speech_to_text,
    text_to_speech,
    translate_text,
)
from app.models.questionnaire import Questionnaire
from app.models.call import CallSession, CallStatus, CallType
from app.models.voice_session import (
    ConversationMessage,
    ConversationState,
    MessageRole,
    VoiceSession,
    VoiceSessionStatus,
)
from app.services.questionnaire_service import DEFAULT_QUESTIONNAIRE_NAME, get_survey_questionnaire
from app.services.response_service import extract_answer, save_answer, save_confirmed_answer
from app.services.reconciliation_service import recalculate as recalculate_reconciliation


# ── Language code mapping ────────────────────────────────────────────────────

DEFAULT_LANGUAGE = "en-IN"

# ── System prompts ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = (
    "You are a friendly, professional AI survey assistant conducting a voice survey. "
    "You must ONLY ask the question that is provided to you. "
    "Do NOT invent additional questions or discuss topics unrelated to the current question. "
    "Keep the meaning of each configured survey question unchanged. "
    "Write all responses in English. The application handles translation. "
    "Keep responses concise — one or two sentences. "
    "Be warm but efficient."
)


# ── Session creation ─────────────────────────────────────────────────────────

def create_voice_session(
    db: Session, survey_id: int, call_session_id: int | None = None, *, commit: bool = True
) -> VoiceSession:
    from app.services.clarification_service import for_call
    from app.models.questionnaire import Question, Questionnaire

    clarification = for_call(db, call_session_id) if call_session_id is not None else None
    question_index = 0
    if clarification:
        question = db.get(Question, clarification.question_id)
        questionnaire = db.get(Questionnaire, question.questionnaire_id)
        questions = sorted(questionnaire.questions, key=lambda q: q.display_order)
        question_index = next(i for i, q in enumerate(questions) if q.id == question.id)
    else:
        questionnaire = get_survey_questionnaire(db, survey_id)
    session = VoiceSession(
        survey_id=survey_id,
        questionnaire_id=questionnaire.id,
        call_session_id=call_session_id,
        state=ConversationState.INITIAL_GREETING,
        current_question_index=question_index,
        status=VoiceSessionStatus.active,
    )
    db.add(session)
    if commit:
        db.commit()
    else:
        db.flush()
    db.refresh(session)
    return session


def get_voice_session(db: Session, session_id: int) -> VoiceSession:
    session = db.execute(
        __import__("sqlalchemy").select(VoiceSession)
        .where(VoiceSession.id == session_id)
        .options(selectinload(VoiceSession.messages))
    ).scalar_one_or_none()
    if session is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Voice session {session_id} not found")
    return session


def stop_voice_session(db: Session, session_id: int) -> VoiceSession:
    """Persist an operator-requested stop without changing completed sessions."""
    db.execute(select(VoiceSession.id).where(VoiceSession.id == session_id).with_for_update()).scalar_one_or_none()
    session = get_voice_session(db, session_id)
    if session.status == VoiceSessionStatus.active:
        session.state = ConversationState.COMPLETED
        session.status = VoiceSessionStatus.abandoned
        _add_message(
            db,
            session,
            MessageRole.agent,
            "This voice session was ended. Goodbye!",
        )
        if session.call_session_id is not None:
            call = db.get(CallSession, session.call_session_id)
            if call and call.status in {CallStatus.accepted, CallStatus.in_progress}:
                call.status = CallStatus.stopped
                call.completed_at = datetime.now(timezone.utc)
            from app.services.clarification_service import finish_for_call
            finish_for_call(db, session.call_session_id)
        db.commit()
    return get_voice_session(db, session_id)


# ── Message helpers ──────────────────────────────────────────────────────────

def _add_message(
    db: Session,
    session: VoiceSession,
    role: MessageRole,
    content: str,
    question_key: str | None = None,
    english_text: str | None = None,
) -> ConversationMessage:
    msg = ConversationMessage(
        session_id=session.id,
        role=role,
        content=content,
        english_text=english_text,
        question_key=question_key,
    )
    db.add(msg)
    db.flush()
    return msg


def _get_questionnaire(db: Session, session: VoiceSession) -> Questionnaire:
    return db.execute(
        __import__("sqlalchemy").select(Questionnaire)
        .where(Questionnaire.id == session.questionnaire_id)
        .options(selectinload(Questionnaire.questions))
    ).scalar_one()


def _is_basic_survey(db: Session, session: VoiceSession) -> bool:
    if session.call_session_id is not None:
        call = db.get(CallSession, session.call_session_id)
        if call and call.call_type == CallType.follow_up:
            return False
    return _get_questionnaire(db, session).name == DEFAULT_QUESTIONNAIRE_NAME


def _conversation_history(db: Session, session: VoiceSession) -> list[dict[str, str]]:
    """Load persisted turns as OpenAI-compatible messages for Sarvam."""
    stored_messages = db.execute(
        select(ConversationMessage)
        .where(ConversationMessage.session_id == session.id)
        .order_by(ConversationMessage.id)
    ).scalars().all()
    role_map = {
        MessageRole.agent: "assistant",
        MessageRole.respondent: "user",
    }
    return [
        {"role": role_map[message.role], "content": message.english_text or message.content}
        for message in stored_messages
        if message.role in role_map
    ]


# ── State machine ────────────────────────────────────────────────────────────

def get_initial_agent_text(session: VoiceSession) -> str:
    """Return the first agent message text (greeting) without DB side-effects."""
    names = [name for _, name, _ in LANGUAGES]
    supported = ", ".join(names[:-1]) + f", and {names[-1]}"
    return (
        "Hello! I am an AI assistant conducting a survey. "
        "This is an automated voice survey. You can stop at any time by saying 'stop' or 'exit'. "
        f"I can speak {supported}. I also support Hinglish. "
        "Which language would you like to use? Please say the name of your preferred language."
    )


def process_turn(
    db: Session,
    session: VoiceSession,
    audio_bytes: bytes | None,
    text_input: str | None = None,
) -> dict:
    """
    Process one conversation turn.

    Accepts either raw audio bytes OR a text string (for testing without mic).
    Returns:
      {
        "state": str,
        "agent_text": str,
        "agent_audio": bytes | None,
        "transcript": str | None,
        "completed": bool,
        "error": str | None,
      }
    """
    result: dict = {
        "state": session.state,
        "agent_text": "",
        "agent_audio": None,
        "transcript": None,
        "completed": False,
        "error": None,
        "retryable": False,
        "language": session.language,
    }

    try:
        # Serialize turns for a session, including requests arriving over REST and WebSocket.
        db.execute(select(VoiceSession.id).where(VoiceSession.id == session.id).with_for_update()).scalar_one()
        db.refresh(session)
        if session.status != VoiceSessionStatus.active:
            return {**result, "state": session.state, "completed": session.state == ConversationState.COMPLETED,
                    "error": "This voice session is no longer active."}
        if session.call_session_id is not None:
            call = db.get(CallSession, session.call_session_id)
            if call and call.status == CallStatus.accepted:
                call.status = CallStatus.in_progress
                call.started_at = datetime.now(timezone.utc)
        # 1. Transcribe respondent audio (if provided)
        if session.state == ConversationState.INITIAL_GREETING:
            session.state = ConversationState.LANGUAGE_SELECTION
        turn_state = session.state
        transcript = text_input
        if audio_bytes and not text_input:
            stt_language = "unknown" if turn_state == ConversationState.LANGUAGE_SELECTION or session.language == "hinglish" else speech_language(session.language)
            transcript = speech_to_text(audio_bytes, stt_language)
        if not transcript or not transcript.strip():
            db.rollback()
            return {**result, "state": session.state, "language": session.language,
                    "error": "No speech or text was detected. Please try again.", "retryable": True}

        result["transcript"] = transcript
        control = _local_control(transcript or "")
        english_transcript = transcript
        if control == "stop" or (control and turn_state in {ConversationState.PURPOSE_AND_CONSENT, ConversationState.ANSWER_CONFIRMATION}):
            english_transcript = control
        elif transcript and turn_state != ConversationState.LANGUAGE_SELECTION and session.language != DEFAULT_LANGUAGE:
            source = "auto" if session.language == "hinglish" else session.language
            english_transcript = translate_text(transcript, source, DEFAULT_LANGUAGE)

        # 2. Store respondent message and tie questionnaire answers to their configured key.
        answer_question_key = None
        extraction = None
        invalid_answer = False
        basic_capture = turn_state == ConversationState.ANSWER_CAPTURE and _is_basic_survey(db, session)
        if transcript and session.state == ConversationState.ANSWER_CAPTURE and not _is_stop_request(english_transcript or ""):
            question = _current_question(db, session)
            if question and basic_capture:
                extraction = extract_answer(question, english_transcript or transcript)
                invalid_answer = extraction[0] is None
            if question and not invalid_answer:
                answer_question_key = question.question_key
        if transcript:
            _add_message(db, session, MessageRole.respondent, transcript, question_key=answer_question_key,
                         english_text=english_transcript if session.language != DEFAULT_LANGUAGE else None)
            if answer_question_key:
                response = save_answer(
                    db, session, answer_question_key, english_transcript or transcript, confirmed=False,
                    source_transcript=transcript, extraction=extraction,
                )
                if response is not None:
                    recalculate_reconciliation(db, response.survey_id, response.question_id)
                    from app.services.clarification_service import link_answer
                    link_answer(db, session.call_session_id, response, confirmed=False)

        # 3. Advance state machine
        confirming_question_key = None
        is_confirming_answer = session.state == ConversationState.ANSWER_CONFIRMATION
        if is_confirming_answer:
            question = _current_question(db, session)
            confirming_question_key = question.question_key if question is not None else None
        if invalid_answer:
            question = _current_question(db, session)
            agent_text = f"Sorry, I couldn't record that answer. {question.question_text}"
        else:
            agent_text = _advance_state(db, session, transcript if turn_state == ConversationState.LANGUAGE_SELECTION else english_transcript)
        result["state"] = session.state
        result["completed"] = session.state == ConversationState.COMPLETED

        # A respondent's explicit yes to the read-back confirms the latest answer.
        if is_confirming_answer and confirming_question_key and _is_affirmative(english_transcript or ""):
            answer_message = db.execute(
                select(ConversationMessage)
                .where(
                    ConversationMessage.session_id == session.id,
                    ConversationMessage.role == MessageRole.respondent,
                    ConversationMessage.question_key == confirming_question_key,
                )
                .order_by(ConversationMessage.id.desc())
                .limit(1)
            ).scalar_one_or_none()
            if answer_message is not None:
                response = save_confirmed_answer(
                    db, session, confirming_question_key, answer_message.english_text or answer_message.content,
                    source_transcript=answer_message.content,
                )
                if response is not None:
                    from app.services.clarification_service import link_answer
                    link_answer(db, session.call_session_id, response, confirmed=True)

        if result["completed"] and session.call_session_id is not None:
            from app.services.clarification_service import finish_for_call
            call = db.get(CallSession, session.call_session_id)
            if call and call.status in {CallStatus.accepted, CallStatus.in_progress}:
                call.status = CallStatus.stopped if session.status == VoiceSessionStatus.abandoned else CallStatus.completed
                call.completed_at = datetime.now(timezone.utc)
            finish_for_call(db, session.call_session_id)

        # 4. Store agent message
        english_agent_text = agent_text
        if session.language != DEFAULT_LANGUAGE:
            target = speech_language(session.language)
            mode = "code-mixed" if session.language == "hinglish" else "modern-colloquial"
            agent_text = translate_text(english_agent_text, DEFAULT_LANGUAGE, target, mode=mode)
        question_key = None
        if session.state == ConversationState.ANSWER_CAPTURE:
            question = _current_question(db, session)
            question_key = question.question_key if question else None
        _add_message(db, session, MessageRole.agent, agent_text, question_key,
                     english_text=english_agent_text if session.language != DEFAULT_LANGUAGE else None)

        db.commit()
        result["agent_text"] = agent_text
        result["language"] = session.language
        # Preserve the turn if speech synthesis is unavailable.
        try:
            result["agent_audio"] = text_to_speech(agent_text, speech_language(session.language))
        except (SarvamConfigurationError, SarvamError):
            result["agent_audio"] = None

    except (SarvamConfigurationError, SarvamError) as exc:
        db.rollback()
        result.update(state=session.state, language=session.language, transcript=None, completed=False,
                      error=f"Voice service unavailable. Please try again. {exc}", retryable=True)
        return result
    except Exception:
        db.rollback()
        result["error"] = "Voice processing failed. Please contact the survey operator."
        session.status = VoiceSessionStatus.error
    if result["error"]:
        if session.call_session_id is not None:
            call = db.get(CallSession, session.call_session_id)
            if call and call.status in {CallStatus.accepted, CallStatus.in_progress}:
                call.status = CallStatus.failed
                call.failure_reason = "Voice processing failed."
                call.completed_at = datetime.now(timezone.utc)
                from app.services.clarification_service import finish_for_call
                finish_for_call(db, call.id)
        db.commit()

    return result


def _advance_state(db: Session, session: VoiceSession, transcript: str | None) -> str:
    """
    Deterministic state machine. Returns the agent's next utterance.
    The LLM is called only to rephrase — question selection is always deterministic.
    """
    state = session.state

    if transcript and _is_stop_request(transcript):
        session.state = ConversationState.COMPLETED
        session.status = VoiceSessionStatus.abandoned
        return "Understood. I will stop this survey now. Goodbye!"

    if state == ConversationState.INITIAL_GREETING:
        session.state = ConversationState.LANGUAGE_SELECTION
        return get_initial_agent_text(session)

    if state == ConversationState.LANGUAGE_SELECTION:
        lang = resolve_language(transcript or "")
        if lang is None:
            return get_initial_agent_text(session)
        session.language = lang
        if _is_basic_survey(db, session):
            return _ask_next_question(db, session)
        session.state = ConversationState.PURPOSE_AND_CONSENT
        return (
            "This survey will ask you a few questions. "
            "Your responses will be recorded and reviewed by a human. "
            "Do you agree to participate? Please say yes or no."
        )

    if state == ConversationState.PURPOSE_AND_CONSENT:
        if not _is_affirmative(transcript or ""):
            if not _is_negative(transcript or ""):
                return "Please say yes or no. Do you agree to participate?"
            session.state = ConversationState.COMPLETED
            session.status = VoiceSessionStatus.abandoned
            return "No problem. Thank you for your time. Goodbye!"
        session.state = ConversationState.QUESTIONNAIRE
        return _ask_next_question(db, session)

    if state == ConversationState.QUESTIONNAIRE:
        # Transition to capture after question is asked
        session.state = ConversationState.ANSWER_CAPTURE
        return _ask_next_question(db, session)

    if state == ConversationState.ANSWER_CAPTURE:
        q = _current_question(db, session)
        if q is None:
            session.state = ConversationState.COMPLETED
            session.status = VoiceSessionStatus.completed
            return "Thank you for completing the survey. Your responses have been recorded. Goodbye!"

        if _is_basic_survey(db, session):
            session.current_question_index += 1
            if _current_question(db, session) is None:
                session.state = ConversationState.COMPLETED
                session.status = VoiceSessionStatus.completed
                return "The survey is completed. Thank you for your time. Goodbye!"
            return _ask_next_question(db, session)

        confirmation = _build_confirmation(
            db, session, transcript or "", q.question_text, session.language
        )
        session.state = ConversationState.ANSWER_CONFIRMATION
        return confirmation

    if state == ConversationState.ANSWER_CONFIRMATION:
        if _is_affirmative(transcript or ""):
            if session.call_session_id is not None:
                from app.services.clarification_service import for_call
                if for_call(db, session.call_session_id):
                    session.state = ConversationState.COMPLETED
                    session.status = VoiceSessionStatus.completed
                    return "Thank you for clarifying your answer. Goodbye!"
            session.current_question_index += 1
            q = _current_question(db, session)
            if q is None:
                session.state = ConversationState.COMPLETED
                session.status = VoiceSessionStatus.completed
                return "Thank you for completing the survey. Your responses have been recorded. Goodbye!"
            session.state = ConversationState.ANSWER_CAPTURE
            return _ask_next_question(db, session)
        else:
            if not _is_negative(transcript or ""):
                return "Please say yes or no. Is your answer correct?"
            # Re-ask same question
            session.state = ConversationState.ANSWER_CAPTURE
            q = _current_question(db, session)
            return f"No problem, let me ask again. {q.question_text}"

    if state == ConversationState.COMPLETED:
        return "This survey session has already been completed. Thank you!"

    return "I'm sorry, something went wrong. Please try again."


# ── Helpers ──────────────────────────────────────────────────────────────────

_LOCAL_YES = {
    "yes", "yeah", "okay", "ok", "correct", "right", "sure",
    "हाँ", "हां", "जी", "हाँ जी", "बिल्कुल", "सही", "haan", "han", "haan ji",
    "হ্যাঁ", "হাঁ", "ঠিক", "ஆம்", "ஆமாம்", "சரி", "అవును", "సరే", "હા", "હાં",
    "ಹೌದು", "ಸರಿ", "അതെ", "ശരി", "हो", "बरोबर", "ਹਾਂ", "ਹਾਂ ਜੀ", "ହଁ", "ହଁ ଆଜ୍ଞା",
}
_LOCAL_NO = {
    "no", "nope", "incorrect", "not correct",
    "नहीं", "नही", "नाही", "nahi", "nahin", "না", "இல்லை", "లేదు", "ના", "નહીં",
    "ಇಲ್ಲ", "ഇല്ല", "ਨਹੀਂ", "ନା",
}
_LOCAL_STOP = {
    "stop", "exit", "quit",
    "रोकें", "बंद", "बंद करें", "थांबा", "বন্ধ", "থামুন", "நிறுத்து", "நிறுத்துங்கள்",
    "ఆపు", "ఆపండి", "બંધ", "નિષ્ઠ", "ನಿಲ್ಲಿಸಿ", "നിർത്തുക", "നിർത്തൂ", "ਬੰਦ", "ବନ୍ଦ",
}


def _local_control(text: str) -> str | None:
    normalized = text.casefold().strip().strip(" .,!?:;।॥")
    if normalized in _LOCAL_YES:
        return "yes"
    if normalized in _LOCAL_NO:
        return "no"
    if normalized in _LOCAL_STOP:
        return "stop"
    return None


def _is_negative(text: str) -> bool:
    return re.search(r"(?<!\w)(?:no|nope|nah|incorrect|not correct|nahi|nahin)(?!\w)", text.casefold()) is not None


def _is_affirmative(text: str) -> bool:
    normalized = text.casefold().strip()
    negatives = ("no", "nope", "nahin", "nahi", "not", "incorrect", "नहीं", "नही", "मत")
    if any(re.search(rf"(?<![\w]){re.escape(word)}(?![\w])", normalized) for word in negatives):
        return False
    english_yes = r"(?<![\w])(?:yes|yeah|yep|sure|ok|okay|correct|right)(?![\w])"
    hindi_yes = ("haan", "han", "ha", "हाँ", "हां", "जी", "बिल्कुल", "सही")
    return bool(re.search(english_yes, normalized)) or any(
        re.search(rf"(?<![\w]){re.escape(word)}(?![\w])", normalized)
        for word in hindi_yes
    )


def _is_stop_request(text: str) -> bool:
    normalized = text.casefold().strip().strip(" .,!?:;।॥")
    return normalized in {"stop", "exit", "quit", "stop the survey", "end the survey", "quit the survey"}


def _current_question(db: Session, session: VoiceSession):
    questionnaire = _get_questionnaire(db, session)
    questions = sorted(questionnaire.questions, key=lambda q: q.display_order)
    idx = session.current_question_index
    if idx >= len(questions):
        return None
    return questions[idx]


def _ask_next_question(db: Session, session: VoiceSession) -> str:
    q = _current_question(db, session)
    if q is None:
        session.state = ConversationState.COMPLETED
        session.status = VoiceSessionStatus.completed
        return "Thank you for completing the survey. Goodbye!"
    session.state = ConversationState.ANSWER_CAPTURE

    prompt = q.question_text
    if session.call_session_id is not None:
        from app.services.clarification_service import for_call
        clarification = for_call(db, session.call_session_id)
        if clarification:
            prompt = clarification.prompt

    if _is_basic_survey(db, session):
        return prompt

    try:
        messages = _conversation_history(db, session)
        messages.append({
            "role": "user",
            "content": (
                "Use the conversation so far to keep a natural tone. Ask only this next "
                f"configured survey question, without adding another question: {prompt}"
            ),
        })
        agent_text = generate_response(
            messages=messages,
            system_prompt=SYSTEM_PROMPT,
        )
    except Exception:
        agent_text = prompt

    return agent_text


def _build_confirmation(
    db: Session,
    session: VoiceSession,
    answer: str,
    question: str,
    language: str,
) -> str:
    try:
        messages = _conversation_history(db, session)
        messages.append({
            "role": "user",
            "content": (
                f"The current configured survey question is: '{question}'. "
                f"The respondent answered: '{answer}'. Use the conversation so far, "
                "confirm only this answer briefly, and ask if it is correct."
            ),
        })
        return generate_response(
            messages=messages,
            system_prompt=SYSTEM_PROMPT,
        )
    except Exception:
        return f"You said: '{answer}'. Is that correct? Please say yes or no."
