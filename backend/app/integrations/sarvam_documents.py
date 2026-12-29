"""Sarvam Document AI asynchronous Parse and Extract jobs."""
import httpx

from app.integrations.sarvam import SarvamError, _client, _json, _post


class TemporaryDocumentError(SarvamError):
    pass


_INSTRUCTIONS = (
    "Digitize this paper survey. Extract all visible survey information, including "
    "the survey title, sections, questions, question numbers, available options, "
    "marked or written answers, respondent details and notes when present. "
    "Preserve the original language and wording. Include additional fields found "
    "in this particular document. Use null for missing or unreadable answers. "
    "Do not infer an answer from an unmarked option or invent information."
)


def submit_document(
    stage: str, filename: str, media_type: str, content: bytes,
    language: str, content_type: str, key: str,
) -> str:
    data = {"language": language, "output_format": "json"}
    if stage == "parse":
        data["content_type"] = content_type
    elif stage == "extract":
        data["instructions"] = _INSTRUCTIONS
    else:
        raise ValueError("Unknown document stage")
    response = _post(
        f"/doc-ai/v1/job/{stage}", f"Document {stage}",
        headers={"Idempotency-Key": key},
        data=data, files={"file": (filename, content, media_type)},
    )
    job_id = _json(response, "Document submission").get("job_id")
    if not isinstance(job_id, str) or not job_id or len(job_id) > 100 or not all(c.isalnum() or c == "-" for c in job_id):
        raise SarvamError("Document submission returned an invalid job ID.")
    return job_id


def _get_job(job_id: str, endpoint: str) -> dict:
    with _client() as client:
        try:
            response = client.get(f"/doc-ai/v1/job/{job_id}/{endpoint}")
        except httpx.HTTPError:
            raise TemporaryDocumentError("Document service could not be reached. Retrying automatically.") from None
        if response.status_code == 429 or response.status_code >= 500:
            raise TemporaryDocumentError(f"Document {endpoint} is temporarily unavailable. Retrying automatically.")
        if not response.is_success:
            raise SarvamError(f"Document {endpoint} failed with HTTP {response.status_code}.")
        return _json(response, f"Document {endpoint}")


def job_status(job_id: str) -> str:
    status = _get_job(job_id, "status").get("status")
    if not isinstance(status, str):
        raise SarvamError("Document service returned an invalid status.")
    return status


def job_results(job_id: str) -> dict:
    return _get_job(job_id, "results")
