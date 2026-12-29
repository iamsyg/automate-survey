from contextlib import asynccontextmanager
import logging
import re

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.errors import (
    http_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
)
from app.api.health import router as health_router
from app.api.dashboard import router as dashboard_router
from app.api.surveys import router as surveys_router
from app.api.respondents import router as respondents_router
from app.api.questionnaires import router as questionnaires_router
from app.api.calls import router as calls_router
from app.api.voice import router as voice_router
from app.api.browser_sessions import router as browser_sessions_router
from app.api.responses import router as responses_router
from app.api.reconciliation import router as reconciliation_router
from app.api.clarifications import router as clarifications_router
from app.api.reviews import router as reviews_router
from app.api.survey_documents import router as survey_documents_router
from app.core.database import get_session_local
from app.services.call_service import process_due_browser_sessions
from app.services.document_service import process_pending_documents


class InvitationLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        message = re.sub(r"([?&]invite_token=)[^&\s]+", r"\1[redacted]", message)
        message = re.sub(r"(/api/browser-sessions/)[^/?\s]+", r"\1[redacted]", message)
        record.msg, record.args = message, ()
        return True


# Invitation URLs are bearer credentials. Keep them out of server logs.
logging.getLogger("uvicorn.access").disabled = True
logging.getLogger("uvicorn.error").addFilter(InvitationLogFilter())


@asynccontextmanager
async def lifespan(_: FastAPI):
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        process_due_browser_sessions,
        "interval",
        seconds=5,
        args=[get_session_local()],
        id="process_due_browser_sessions",
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        process_pending_documents,
        "interval",
        seconds=15,
        args=[get_session_local()],
        id="process_pending_documents",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)

app = FastAPI(title="AI Survey Platform", version="0.1.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Error handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# Routers
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(surveys_router)
app.include_router(respondents_router)
app.include_router(questionnaires_router)
app.include_router(calls_router)
app.include_router(voice_router)
app.include_router(browser_sessions_router)
app.include_router(responses_router)
app.include_router(reconciliation_router)
app.include_router(clarifications_router)
app.include_router(reviews_router)
app.include_router(survey_documents_router)
