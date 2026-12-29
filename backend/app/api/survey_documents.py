import json
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.survey import Survey
from app.models.survey_document import SurveyDocument
from app.services import document_service

router = APIRouter(prefix="/api/surveys/{survey_id}/documents", tags=["survey documents"])


class ApprovalRequest(BaseModel):
    data: dict[str, Any]


def _out(document: SurveyDocument, *, detail: bool = False) -> dict:
    result = {
        "id": document.id, "survey_id": document.survey_id, "filename": document.filename,
        "media_type": document.media_type, "size_bytes": document.size_bytes,
        "language": document.language, "content_type": document.content_type,
        "status": document.status, "error": document.error,
        "created_at": document.created_at, "approved_at": document.approved_at,
    }
    if detail:
        result.update(parse_result=document.parse_result, extraction=document.extraction,
                      reviewed_data=document.reviewed_data)
    return result


@router.get("/options")
def options():
    return [{"code": code, "name": name} for code, name in document_service.DOCUMENT_LANGUAGES.items()]


@router.get("")
def list_documents(survey_id: int, db: Session = Depends(get_db)):
    if db.get(Survey, survey_id) is None:
        raise HTTPException(404, "Survey not found.")
    rows = db.scalars(select(SurveyDocument).where(SurveyDocument.survey_id == survey_id)
                      .order_by(SurveyDocument.id.desc()))
    return [_out(row) for row in rows]


@router.post("", status_code=201)
def upload_document(
    survey_id: int, file: UploadFile = File(...), language: str = Form("en-IN"),
    content_type: str = Form("mixed"), db: Session = Depends(get_db),
):
    content = file.file.read(document_service.MAX_FILE_BYTES + 1)
    document = document_service.create_document(db, survey_id, file.filename or "document", content, language, content_type)
    return _out(document, detail=True)


@router.get("/{document_id}")
def get_document(survey_id: int, document_id: int, db: Session = Depends(get_db)):
    return _out(document_service.get_document(db, survey_id, document_id), detail=True)


@router.get("/{document_id}/file")
def download_document(survey_id: int, document_id: int, db: Session = Depends(get_db)):
    document = document_service.get_document(db, survey_id, document_id)
    return Response(
        content=document.original_file, media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(document.filename, safe='')}",
                 "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/{document_id}/refresh")
def refresh_document(survey_id: int, document_id: int, db: Session = Depends(get_db)):
    return _out(document_service.advance_document(db, survey_id, document_id), detail=True)


@router.post("/{document_id}/retry")
def retry_document(survey_id: int, document_id: int, db: Session = Depends(get_db)):
    return _out(document_service.retry_document(db, survey_id, document_id), detail=True)


@router.post("/{document_id}/approve")
def approve_document(survey_id: int, document_id: int, body: ApprovalRequest, db: Session = Depends(get_db)):
    try:
        size = len(json.dumps(body.data, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    except ValueError:
        raise HTTPException(422, "Invalid JSON data.") from None
    if size > 2 * 1024 * 1024:
        raise HTTPException(413, "Reviewed data must be at most 2 MB.")
    return _out(document_service.approve_document(db, survey_id, document_id, body.data), detail=True)
