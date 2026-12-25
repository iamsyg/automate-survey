from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.respondent import (
    RespondentCreate, RespondentUpdate, RespondentResponse,
    GroupCreate, GroupResponse, AddMemberRequest,
)
from app.services import respondent_service

router = APIRouter(tags=["respondents"])


# --- Respondents ---

@router.post(
    "/api/surveys/{survey_id}/respondents",
    response_model=RespondentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_respondent(survey_id: int, data: RespondentCreate, db: Session = Depends(get_db)):
    return respondent_service.create_respondent(db, survey_id, data)


@router.get(
    "/api/surveys/{survey_id}/respondents",
    response_model=list[RespondentResponse],
)
def list_respondents(survey_id: int, db: Session = Depends(get_db)):
    return respondent_service.list_respondents(db, survey_id)


@router.patch(
    "/api/respondents/{respondent_id}",
    response_model=RespondentResponse,
)
def update_respondent(respondent_id: int, data: RespondentUpdate, db: Session = Depends(get_db)):
    return respondent_service.update_respondent(db, respondent_id, data)


@router.delete(
    "/api/respondents/{respondent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_respondent(respondent_id: int, db: Session = Depends(get_db)):
    respondent_service.delete_respondent(db, respondent_id)


# --- Groups ---

@router.post(
    "/api/surveys/{survey_id}/groups",
    response_model=GroupResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_group(survey_id: int, data: GroupCreate, db: Session = Depends(get_db)):
    return respondent_service.create_group(db, survey_id, data)


@router.get(
    "/api/surveys/{survey_id}/groups",
    response_model=list[GroupResponse],
)
def list_groups(survey_id: int, db: Session = Depends(get_db)):
    return respondent_service.list_groups(db, survey_id)


@router.post(
    "/api/groups/{group_id}/respondents",
    response_model=GroupResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(group_id: int, data: AddMemberRequest, db: Session = Depends(get_db)):
    return respondent_service.add_member_to_group(db, group_id, data)


@router.get(
    "/api/groups/{group_id}/respondents",
    response_model=GroupResponse,
)
def list_group_members(group_id: int, db: Session = Depends(get_db)):
    return respondent_service.list_group_members(db, group_id)
