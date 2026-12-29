import json
import re
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.integrations.sarvam import generate_response
from app.models.call import CallSession
from app.models.questionnaire import Question, QuestionResponseType
from app.models.respondent import Respondent, RespondentGroup
from app.models.response import ResponseCorrection, ResponseStatus, SurveyResponse
from app.models.survey import Survey
from app.models.voice_session import VoiceSession
from app.schemas.response import ResponseValue


class ExtractedAnswer(BaseModel):
    value: str | int | bool | None
    confidence: float | None = None


def _validated_value(question: Question, value: Any) -> Any:
    response_type = question.response_type
    if value is None:
        if question.required:
            raise ValueError("A required question cannot have an empty value")
        return None

    if response_type == QuestionResponseType.text:
        if not isinstance(value, str):
            raise ValueError("Expected text")
        if len(value) < question.validation_rules.get("min_length", 0):
            raise ValueError("Text is shorter than the configured minimum")
        if len(value) > question.validation_rules.get("max_length", 2**31):
            raise ValueError("Text exceeds the configured maximum")
        return value.strip()
    if response_type == QuestionResponseType.integer:
        if type(value) is not int:
            raise ValueError("Expected an integer")
        if value < question.validation_rules.get("min", -(2**31)) or value > question.validation_rules.get("max", 2**31):
            raise ValueError("Integer is outside the configured range")
        return value
    if response_type == QuestionResponseType.boolean:
        if type(value) is not bool:
            raise ValueError("Expected a boolean")
        return value
    if response_type == QuestionResponseType.choice:
        choices = question.validation_rules.get("choices", [])
        match = next((choice for choice in choices if isinstance(value, str) and choice.casefold() == value.strip().casefold()), None)
        if match is None:
            raise ValueError("Value is not one of the configured choices")
        return match
    raise ValueError("Unsupported question response type")


def extract_answer(question: Question, transcript: str) -> tuple[Any, float | None, str]:
    prompt = (
        "Extract only the answer to the configured survey question from the respondent transcript. "
        "Return one JSON object with keys value and confidence. Use a JSON string, integer, boolean, "
        "or null according to the required response type. Use null if the transcript does not answer it. "
        "Use only information the respondent explicitly provided. Never infer gender from a name. "
        "Confidence must be between 0 and 1. Do not include markdown.\n"
        f"Question key: {question.question_key}\nQuestion: {question.question_text}\n"
        f"Response type: {question.response_type.value}\nValidation rules: {json.dumps(question.validation_rules)}\n"
        f"Respondent transcript: {transcript}"
    )
    try:
        text = generate_response([], prompt)
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match is None:
            raise ValueError("Extractor did not return a JSON object")
        result = ExtractedAnswer.model_validate_json(match.group(0))
        value = _validated_value(question, result.value)
        confidence = result.confidence
        if confidence is not None and not 0 <= confidence <= 1:
            confidence = None
        return value, confidence, "sarvam_105b"
    except Exception:
        # Keep a valid, auditable answer when the model is unavailable or its output is invalid.
        fallback: Any = transcript.strip() if question.response_type == QuestionResponseType.text else None
        if question.response_type == QuestionResponseType.integer:
            number = re.search(r"(?<!\d)-?\d+(?!\d)", transcript)
            fallback = int(number.group(0)) if number else None
        if question.response_type == QuestionResponseType.boolean:
            normalized = transcript.casefold()
            if any(word in normalized for word in ("yes", "true", "haan", "correct")):
                fallback = True
            elif any(word in normalized for word in ("no", "false", "nahin", "nahi")):
                fallback = False
        if question.response_type == QuestionResponseType.choice:
            fallback = next((choice for choice in question.validation_rules.get("choices", []) if choice.casefold() in transcript.casefold()), None)
        try:
            return _validated_value(question, fallback), None, "deterministic_fallback"
        except (TypeError, ValueError, ValidationError):
            return None, None, "deterministic_fallback"


def save_answer(
    db: Session,
    voice_session: VoiceSession,
    question_key: str,
    transcript: str,
    *,
    confirmed: bool,
    source_transcript: str | None = None,
    extraction: tuple[Any, float | None, str] | None = None,
) -> SurveyResponse | None:
    if voice_session.call_session_id is None:
        return None
    call = db.get(CallSession, voice_session.call_session_id)
    question = db.execute(
        select(Question).where(
            Question.questionnaire_id == voice_session.questionnaire_id,
            Question.question_key == question_key,
        )
    ).scalar_one_or_none()
    if call is None or question is None:
        return None
    existing = db.execute(
        select(SurveyResponse).where(
            SurveyResponse.call_session_id == call.id,
            SurveyResponse.question_id == question.id,
        )
    ).scalar_one_or_none()
    if existing and existing.status in {ResponseStatus.confirmed, ResponseStatus.corrected}:
        return existing
    raw_transcript = source_transcript if source_transcript is not None else transcript
    if existing and existing.raw_transcript == raw_transcript:
        if confirmed:
            existing.confirmed_value = existing.extracted_value
            existing.status = ResponseStatus.confirmed
        return existing

    value, confidence, source = extraction if extraction is not None else extract_answer(question, transcript)
    if existing:
        existing.raw_transcript = raw_transcript
        existing.extracted_value = {"value": value}
        existing.confirmed_value = {"value": value} if confirmed else None
        existing.confidence_score = confidence
        existing.source = source
        existing.status = ResponseStatus.confirmed if confirmed else ResponseStatus.unconfirmed
        return existing

    response = SurveyResponse(
        survey_id=call.survey_id,
        respondent_id=call.respondent_id,
        respondent_group_id=call.respondent_group_id,
        call_session_id=call.id,
        question_id=question.id,
        raw_transcript=raw_transcript,
        extracted_value={"value": value},
        confirmed_value={"value": value} if confirmed else None,
        confidence_score=confidence,
        source=source,
        status=ResponseStatus.confirmed if confirmed else ResponseStatus.unconfirmed,
    )
    db.add(response)
    return response


def save_confirmed_answer(
    db: Session, voice_session: VoiceSession, question_key: str, transcript: str,
    *, source_transcript: str | None = None,
) -> SurveyResponse | None:
    response = save_answer(db, voice_session, question_key, transcript, confirmed=True, source_transcript=source_transcript)
    if response is not None:
        from app.services.reconciliation_service import recalculate
        recalculate(db, response.survey_id, response.question_id)
    return response


def _response_query():
    return select(SurveyResponse).options(
        joinedload(SurveyResponse.question),
        joinedload(SurveyResponse.respondent),
        joinedload(SurveyResponse.respondent_group),
        selectinload(SurveyResponse.corrections),
    )


def _out(response: SurveyResponse, include_corrections: bool = False) -> dict[str, Any]:
    respondent = response.respondent
    return {
        "id": response.id,
        "survey_id": response.survey_id,
        "respondent_id": response.respondent_id,
        "respondent_name": respondent.full_name if respondent else (response.respondent_group.group_name if response.respondent_group else None),
        "respondent_group_id": response.respondent_group_id,
        "call_session_id": response.call_session_id,
        "question_id": response.question_id,
        "question_key": response.question.question_key,
        "question_text": response.question.question_text,
        "response_type": response.question.response_type,
        "raw_transcript": response.raw_transcript,
        "extracted_value": response.extracted_value,
        "confirmed_value": response.confirmed_value,
        "confidence_score": response.confidence_score,
        "source": response.source,
        "status": response.status,
        "created_at": response.created_at,
        "updated_at": response.updated_at,
        "corrections": response.corrections if include_corrections else [],
    }


def list_responses(db: Session, survey_id: int, respondent_id: int | None, call_session_id: int | None, question_key: str | None, page: int, page_size: int) -> dict[str, Any]:
    if db.get(Survey, survey_id) is None:
        raise HTTPException(status_code=404, detail=f"Survey {survey_id} not found")
    query = _response_query().where(SurveyResponse.survey_id == survey_id)
    if respondent_id is not None:
        query = query.where(SurveyResponse.respondent_id == respondent_id)
    if call_session_id is not None:
        query = query.where(SurveyResponse.call_session_id == call_session_id)
    if question_key is not None:
        query = query.join(Question).where(Question.question_key == question_key)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(SurveyResponse.created_at.desc(), SurveyResponse.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().unique().all()
    return {"items": [_out(row) for row in rows], "total": total, "page": page, "page_size": page_size, "pages": (total + page_size - 1) // page_size}


def get_response(db: Session, response_id: int) -> dict[str, Any]:
    response = db.execute(_response_query().where(SurveyResponse.id == response_id)).scalars().unique().one_or_none()
    if response is None:
        raise HTTPException(status_code=404, detail=f"Response {response_id} not found")
    return _out(response, include_corrections=True)


def correct_response(db: Session, response_id: int, corrected_value: dict[str, Any], note: str | None) -> dict[str, Any]:
    response = db.execute(select(SurveyResponse).where(SurveyResponse.id == response_id).with_for_update()).scalar_one_or_none()
    if response is None:
        raise HTTPException(status_code=404, detail=f"Response {response_id} not found")
    try:
        value = _validated_value(response.question, corrected_value.get("value"))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    previous = response.confirmed_value or response.extracted_value
    correction = ResponseCorrection(response_id=response.id, previous_value=previous, corrected_value={"value": value}, note=note)
    db.add(correction)
    response.confirmed_value = {"value": value}
    response.status = ResponseStatus.corrected
    from app.services.reconciliation_service import recalculate
    recalculate(db, response.survey_id, response.question_id)
    db.commit()
    return get_response(db, response.id)
