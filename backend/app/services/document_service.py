from datetime import datetime, timezone
import logging
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations import sarvam_documents
from app.integrations.sarvam import SarvamConfigurationError, SarvamError
from app.models.survey import Survey
from app.models.survey_document import SurveyDocument

MAX_FILE_BYTES = 10 * 1024 * 1024
ACTIVE_STATUSES = {"queued", "parsing", "extracting"}
DOCUMENT_LANGUAGES = {
    "en-IN": "English", "hi-IN": "Hindi", "bn-IN": "Bengali", "ta-IN": "Tamil",
    "te-IN": "Telugu", "gu-IN": "Gujarati", "kn-IN": "Kannada", "ml-IN": "Malayalam",
    "mr-IN": "Marathi", "pa-IN": "Punjabi", "od-IN": "Odia", "as-IN": "Assamese",
    "brx-IN": "Bodo", "doi-IN": "Dogri", "kok-IN": "Konkani", "ks-IN": "Kashmiri",
    "mai-IN": "Maithili", "mni-IN": "Manipuri", "ne-IN": "Nepali", "sa-IN": "Sanskrit",
    "sat-IN": "Santali", "sd-IN": "Sindhi", "ur-IN": "Urdu",
}


def _media_type(content: bytes) -> str | None:
    if content.startswith(b"%PDF-"):
        return "application/pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    return None


def create_document(db: Session, survey_id: int, filename: str, content: bytes, language: str, content_type: str) -> SurveyDocument:
    if db.get(Survey, survey_id) is None:
        raise HTTPException(404, "Survey not found.")
    if not content or len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "Upload a non-empty file of at most 10 MB.")
    media_type = _media_type(content)
    if media_type is None:
        raise HTTPException(415, "Upload a PDF, PNG, JPEG or TIFF file.")
    if language not in DOCUMENT_LANGUAGES or content_type not in {"printed", "handwritten", "mixed"}:
        raise HTTPException(422, "Choose a supported language and content type.")
    safe_name = "".join(char for char in filename.replace("\\", "/").split("/")[-1] if char.isprintable())[:255] or "survey-document"
    document = SurveyDocument(
        survey_id=survey_id, filename=safe_name, media_type=media_type, size_bytes=len(content),
        original_file=content, language=language, content_type=content_type, status="queued",
    )
    db.add(document)
    db.commit()
    return advance_document(db, survey_id, document.id)


def get_document(db: Session, survey_id: int, document_id: int, *, lock: bool = False) -> SurveyDocument:
    query = select(SurveyDocument).where(SurveyDocument.id == document_id, SurveyDocument.survey_id == survey_id)
    if lock:
        query = query.with_for_update()
    document = db.scalar(query)
    if document is None:
        raise HTTPException(404, "Document not found.")
    return document


def advance_document(db: Session, survey_id: int, document_id: int) -> SurveyDocument:
    document = get_document(db, survey_id, document_id, lock=True)
    if document.status not in ACTIVE_STATUSES:
        return document
    try:
        stage = "parse" if document.parse_result is None else "extract"
        job_id = document.parse_job_id if stage == "parse" else document.extract_job_id
        if not job_id:
            job_id = sarvam_documents.submit_document(
                stage, document.filename, document.media_type, document.original_file,
                document.language, document.content_type,
                document.parse_key if stage == "parse" else document.extract_key,
            )
            if stage == "parse":
                document.parse_job_id = job_id
            else:
                document.extract_job_id = job_id
            document.status = "parsing" if stage == "parse" else "extracting"
        else:
            status = sarvam_documents.job_status(job_id)
            if status in {"failed", "rejected"}:
                # A terminal job needs a new idempotency key on retry.
                if stage == "parse":
                    document.parse_job_id, document.parse_key = None, str(uuid4())
                else:
                    document.extract_job_id, document.extract_key = None, str(uuid4())
                document.status = "failed"
                document.error = f"Sarvam {stage} job {status}. You can retry."
            elif status in {"completed", "partially_completed"}:
                result = sarvam_documents.job_results(job_id)
                if stage == "parse":
                    document.parse_result = result
                    document.status = "queued"
                else:
                    if not isinstance(result.get("result"), dict):
                        raise SarvamError("Document extraction returned no usable object.")
                    document.extraction = result
                    document.status = "review"
            elif status not in {"pending", "running", "processing", "queued"}:
                raise SarvamError("Document service returned an unrecognized status.")
        if document.status != "failed":
            document.error = None
    except sarvam_documents.TemporaryDocumentError as exc:
        document.error = str(exc)
    except (SarvamConfigurationError, SarvamError) as exc:
        document.status = "failed"
        document.error = str(exc)
    # Rotate pending jobs through the scheduler's batch, even if their status did not change.
    document.updated_at = datetime.now(timezone.utc)
    db.commit()
    return document


def retry_document(db: Session, survey_id: int, document_id: int) -> SurveyDocument:
    document = get_document(db, survey_id, document_id, lock=True)
    if document.status != "failed":
        raise HTTPException(409, "Only failed documents can be retried.")
    document.status, document.error = "queued", None
    db.commit()
    return advance_document(db, survey_id, document_id)


def approve_document(db: Session, survey_id: int, document_id: int, data: dict) -> SurveyDocument:
    document = get_document(db, survey_id, document_id, lock=True)
    if document.status != "review":
        raise HTTPException(409, "Document is not ready for review.")
    document.reviewed_data = data
    document.status = "approved"
    document.approved_at = datetime.now(timezone.utc)
    db.commit()
    return document


def process_pending_documents(session_factory) -> None:
    """Advance uploaded jobs even when the Documents tab is closed."""
    with session_factory() as db:
        pending = list(db.execute(
            select(SurveyDocument.survey_id, SurveyDocument.id)
            .where(SurveyDocument.status.in_(ACTIVE_STATUSES))
            .order_by(SurveyDocument.updated_at.asc()).limit(20)
        ))
    for survey_id, document_id in pending:
        try:
            with session_factory() as db:
                advance_document(db, survey_id, document_id)
        except Exception:
            logging.getLogger(__name__).warning("Could not advance survey document %s.", document_id)
