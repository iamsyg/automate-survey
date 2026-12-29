from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.respondent import Respondent, RespondentGroup, RespondentGroupMember
from app.models.survey import Survey
from app.schemas.respondent import RespondentCreate, RespondentUpdate, GroupCreate, AddMemberRequest


def _get_survey_or_404(db: Session, survey_id: int) -> Survey:
    survey = db.get(Survey, survey_id)
    if not survey:
        raise HTTPException(status_code=404, detail=f"Survey {survey_id} not found")
    return survey


def _get_respondent_or_404(db: Session, respondent_id: int) -> Respondent:
    r = db.get(Respondent, respondent_id)
    if not r:
        raise HTTPException(status_code=404, detail=f"Respondent {respondent_id} not found")
    return r


def _get_group_or_404(db: Session, group_id: int) -> RespondentGroup:
    g = db.get(RespondentGroup, group_id)
    if not g:
        raise HTTPException(status_code=404, detail=f"Group {group_id} not found")
    return g


# --- Respondents ---

def create_respondent(db: Session, survey_id: int, data: RespondentCreate) -> Respondent:
    _get_survey_or_404(db, survey_id)
    respondent = Respondent(survey_id=survey_id, **data.model_dump())
    db.add(respondent)
    db.commit()
    db.refresh(respondent)
    return respondent


def list_respondents(db: Session, survey_id: int) -> list[Respondent]:
    _get_survey_or_404(db, survey_id)
    return db.execute(
        select(Respondent)
        .where(Respondent.survey_id == survey_id)
        .order_by(Respondent.created_at)
    ).scalars().all()


def update_respondent(db: Session, respondent_id: int, data: RespondentUpdate) -> Respondent:
    respondent = _get_respondent_or_404(db, respondent_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(respondent, field, value)
    from app.services.reconciliation_service import recalculate
    recalculate(db, respondent.survey_id)
    db.commit()
    db.refresh(respondent)
    return respondent


def delete_respondent(db: Session, respondent_id: int) -> None:
    respondent = _get_respondent_or_404(db, respondent_id)
    survey_id = respondent.survey_id
    db.delete(respondent)
    from app.services.reconciliation_service import recalculate
    recalculate(db, survey_id)
    db.commit()


# --- Groups ---

def create_group(db: Session, survey_id: int, data: GroupCreate) -> RespondentGroup:
    _get_survey_or_404(db, survey_id)
    group = RespondentGroup(survey_id=survey_id, **data.model_dump())
    db.add(group)
    db.commit()
    db.refresh(group)
    return group


def list_groups(db: Session, survey_id: int) -> list[RespondentGroup]:
    _get_survey_or_404(db, survey_id)
    return db.execute(
        select(RespondentGroup)
        .where(RespondentGroup.survey_id == survey_id)
        .order_by(RespondentGroup.created_at)
    ).scalars().all()


def add_member_to_group(
    db: Session, group_id: int, data: AddMemberRequest
) -> RespondentGroup:
    group = _get_group_or_404(db, group_id)
    respondent = _get_respondent_or_404(db, data.respondent_id)

    # Validate same survey
    if respondent.survey_id != group.survey_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Respondent and group must belong to the same survey.",
        )

    # Prevent duplicate membership
    existing = db.execute(
        select(RespondentGroupMember).where(
            RespondentGroupMember.group_id == group_id,
            RespondentGroupMember.respondent_id == data.respondent_id,
        )
    ).scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Respondent is already a member of this group.",
        )

    # If this member is primary, clear existing primary
    if data.is_primary:
        db.execute(
            select(RespondentGroupMember).where(
                RespondentGroupMember.group_id == group_id,
                RespondentGroupMember.is_primary == True,  # noqa: E712
            )
        )
        for m in group.members:
            if m.is_primary:
                m.is_primary = False

    member = RespondentGroupMember(
        group_id=group_id,
        respondent_id=data.respondent_id,
        is_primary=data.is_primary,
    )
    db.add(member)
    from app.services.reconciliation_service import recalculate
    recalculate(db, group.survey_id)
    db.commit()
    db.refresh(group)
    return group


def list_group_members(db: Session, group_id: int) -> RespondentGroup:
    group = _get_group_or_404(db, group_id)
    return group
