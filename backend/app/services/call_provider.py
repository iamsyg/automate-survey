from typing import Protocol
from uuid import uuid4


class CallProvider(Protocol):
    name: str

    def initiate(self, call_session_id: int) -> str:
        """Start a call and return the provider's unique call ID."""


class MockCallProvider:
    name = "mock"

    def initiate(self, call_session_id: int) -> str:
        return f"mock-{call_session_id}-{uuid4().hex[:12]}"


def get_call_provider() -> CallProvider:
    return MockCallProvider()
