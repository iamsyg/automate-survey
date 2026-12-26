"""
Call provider interface.

get_call_provider() returns TwilioCallProvider when Twilio credentials are set,
otherwise falls back to MockCallProvider.
"""

from typing import Protocol
from uuid import uuid4

from app.core.config import settings


class CallProvider(Protocol):
    name: str

    def initiate(self, call_session_id: int, to_number: str | None = None) -> str:
        """Start a call and return the provider's unique call ID."""


class MockCallProvider:
    name = "mock"

    def initiate(self, call_session_id: int, to_number: str | None = None) -> str:
        return f"mock-{call_session_id}-{uuid4().hex[:12]}"


class TwilioCallProvider:
    name = "twilio"

    def initiate(self, call_session_id: int, to_number: str | None = None) -> str:
        from app.integrations.twilio_client import initiate_call
        if not to_number:
            raise ValueError("to_number is required for Twilio calls.")
        return initiate_call(to_number, call_session_id)


def get_call_provider() -> CallProvider:
    if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
        return TwilioCallProvider()
    return MockCallProvider()


def is_twilio_configured() -> bool:
    return bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN)
