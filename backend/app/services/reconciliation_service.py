import hashlib
import json
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.questionnaire import Question, Questionnaire
from app.models.reconciliation import ReconciliationResult, ReconciliationRule, ReconciliationSource, ReconciliationStatus
from app.models.respondent import Respondent, RespondentGroup, RespondentGroupMember
from app.models.response import ResponseStatus, SurveyResponse
from app.models.survey import Survey
from app.schemas.reconciliation import ReconciliationRuleCreate


def _survey_or_404(db: Session, survey_id: int) -> None:
    if db.get(Survey, survey_id) is None:
        raise HTTPException(status_code=404, detail=f"Survey {survey_id} not found")


def create_rule(db: Session, survey_id: int, data: ReconciliationRuleCreate) -> ReconciliationRule:
    _survey_or_404(db, survey_id)
    question = db.execute(select(Question).join(Questionnaire).where(
        Question.id == data.question_id, Questionnaire.survey_id == survey_id
    )).scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=422, detail="Question must belong to the selected survey.")
    if data.respondent_group_id is not None:
        group = db.get(RespondentGroup, data.respondent_group_id)
        if group is None or group.survey_id != survey_id:
            raise HTTPException(status_code=422, detail="Group must belong to the selected survey.")
        scope_key = f"group:{group.id}"
        respondent_ids = None
    else:
        respondent_ids = sorted(data.respondent_ids or [])
        found = db.scalars(select(Respondent.id).where(
            Respondent.survey_id == survey_id, Respondent.id.in_(respondent_ids)
        )).all()
        if len(found) != len(respondent_ids):
            raise HTTPException(status_code=422, detail="All respondents must belong to the selected survey.")
        digest = hashlib.sha256(",".join(map(str, respondent_ids)).encode()).hexdigest()
        scope_key = f"respondents:{digest}"
    rule = ReconciliationRule(survey_id=survey_id, question_id=question.id,
                              respondent_group_id=data.respondent_group_id,
                              respondent_ids=respondent_ids, scope_key=scope_key, enabled=True)
    db.add(rule)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This question and comparison scope are already configured.") from exc
    _recalculate_rule(db, rule)
    db.commit()
    db.refresh(rule)
    return rule


def list_rules(db: Session, survey_id: int) -> list[ReconciliationRule]:
    _survey_or_404(db, survey_id)
    return list(db.scalars(select(ReconciliationRule).where(ReconciliationRule.survey_id == survey_id).order_by(ReconciliationRule.id)))


def delete_rule(db: Session, survey_id: int, rule_id: int) -> None:
    rule = db.execute(select(ReconciliationRule).where(
        ReconciliationRule.id == rule_id, ReconciliationRule.survey_id == survey_id
    ).with_for_update()).scalar_one_or_none()
    if rule is None:
        raise HTTPException(status_code=404, detail="Reconciliation rule not found.")
    db.delete(rule)
    db.commit()


def _participant_ids(db: Session, rule: ReconciliationRule) -> list[int]:
    if rule.respondent_group_id is not None:
        return sorted(set(db.scalars(select(RespondentGroupMember.respondent_id).join(
            Respondent, Respondent.id == RespondentGroupMember.respondent_id
        ).where(RespondentGroupMember.group_id == rule.respondent_group_id,
                Respondent.survey_id == rule.survey_id)).all()))
    return rule.respondent_ids or []


def _canonical(value: Any) -> str:
    if isinstance(value, str):
        value = " ".join(value.split()).casefold()
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _recalculate_rule(db: Session, rule: ReconciliationRule) -> ReconciliationResult:
    ids = _participant_ids(db, rule)
    people = {p.id: p for p in db.scalars(select(Respondent).where(
        Respondent.survey_id == rule.survey_id, Respondent.id.in_(ids)
    ))} if ids else {}
    responses = db.scalars(select(SurveyResponse).where(
        SurveyResponse.survey_id == rule.survey_id, SurveyResponse.question_id == rule.question_id,
        SurveyResponse.respondent_id.in_(ids),
    ).order_by(SurveyResponse.created_at.desc(), SurveyResponse.id.desc())).all() if ids else []
    latest = {}
    for response in responses:
        latest.setdefault(response.respondent_id, response)

    values = []
    sources = []
    missing = []
    pending = []
    for person_id in ids:
        person = people.get(person_id)
        response = latest.get(person_id)
        value = None
        if response is not None:
            sources.append(response.id)
            value = (response.confirmed_value or response.extracted_value or {}).get("value")
        values.append({"respondent_id": person_id, "respondent_name": person.full_name if person else f"Respondent #{person_id}",
                       "response_id": response.id if response else None, "value": value})
        if value is None or person is None:
            missing.append(person_id)
        elif response.status == ResponseStatus.unconfirmed:
            pending.append(person_id)

    if len(ids) < 2 or missing:
        status = ReconciliationStatus.incomplete
        explanation = "At least two respondents are required." if len(ids) < 2 else "One or more configured respondents have no usable answer."
    elif pending:
        status = ReconciliationStatus.human_review
        explanation = "One or more answers have not been confirmed."
    elif len({_canonical(item["value"]) for item in values}) == 1:
        status = ReconciliationStatus.consistent
        explanation = "All confirmed answers agree."
    else:
        status = ReconciliationStatus.needs_clarification
        explanation = "Confirmed answers differ. Review the linked responses for clarification."

    result = db.execute(select(ReconciliationResult).where(ReconciliationResult.rule_id == rule.id)).scalar_one_or_none()
    if result is None:
        result = ReconciliationResult(rule_id=rule.id, survey_id=rule.survey_id,
                                      respondent_group_id=rule.respondent_group_id, question_id=rule.question_id)
        db.add(result)
    result.status = status
    result.explanation = explanation
    result.compared_values = values
    db.flush()
    # Replace source links together with the snapshot of compared values.
    result.sources.clear()
    db.flush()
    result.sources.extend(ReconciliationSource(response_id=response_id) for response_id in sources)
    db.flush()
    from app.services.clarification_service import resolve_consistent
    resolve_consistent(db, result)
    return result


def recalculate(db: Session, survey_id: int, question_id: int | None = None) -> int:
    _survey_or_404(db, survey_id)
    db.flush()
    query = select(ReconciliationRule).where(ReconciliationRule.survey_id == survey_id, ReconciliationRule.enabled.is_(True))
    if question_id is not None:
        query = query.where(ReconciliationRule.question_id == question_id)
    rules = db.scalars(query.order_by(ReconciliationRule.id).with_for_update()).all()
    for rule in rules:
        _recalculate_rule(db, rule)
    return len(rules)


def _out(result: ReconciliationResult) -> dict[str, Any]:
    return {"id": result.id, "survey_id": result.survey_id, "respondent_group_id": result.respondent_group_id,
            "respondent_group_name": result.respondent_group.group_name if result.respondent_group else None,
            "question_id": result.question_id, "question_key": result.question.question_key,
            "question_text": result.question.question_text, "status": result.status,
            "explanation": result.explanation, "compared_values": result.compared_values,
            "created_at": result.created_at, "updated_at": result.updated_at}


def list_results(db: Session, survey_id: int, status: ReconciliationStatus | None,
                 group_id: int | None, page: int, page_size: int) -> dict[str, Any]:
    _survey_or_404(db, survey_id)
    query = select(ReconciliationResult).where(ReconciliationResult.survey_id == survey_id)
    if status is not None:
        query = query.where(ReconciliationResult.status == status)
    if group_id is not None:
        query = query.where(ReconciliationResult.respondent_group_id == group_id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(ReconciliationResult.id).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [_out(row) for row in rows], "total": total, "page": page,
            "page_size": page_size, "pages": (total + page_size - 1) // page_size}


def get_result(db: Session, result_id: int) -> dict[str, Any]:
    result = db.get(ReconciliationResult, result_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Reconciliation result not found.")
    return _out(result)
