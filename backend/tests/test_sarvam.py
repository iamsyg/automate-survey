import httpx
import pytest

from app.integrations import sarvam


def test_rate_limit_is_retried_once_without_exposing_body(monkeypatch):
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(429, text="sensitive provider detail")

    monkeypatch.setattr(sarvam, "_client", lambda: httpx.Client(
        base_url="https://example.invalid", transport=httpx.MockTransport(respond)))
    monkeypatch.setattr(sarvam.time, "sleep", lambda _: None)
    with pytest.raises(sarvam.SarvamError) as error:
        sarvam.generate_response([], "test")
    assert len(calls) == 2
    assert "sensitive" not in str(error.value)


def test_read_timeout_is_not_retried(monkeypatch):
    calls = []

    def respond(request):
        calls.append(request)
        raise httpx.ReadTimeout("sensitive detail", request=request)

    monkeypatch.setattr(sarvam, "_client", lambda: httpx.Client(
        base_url="https://example.invalid", transport=httpx.MockTransport(respond)))
    with pytest.raises(sarvam.SarvamError) as error:
        sarvam.generate_response([], "test")
    assert len(calls) == 1
    assert "sensitive" not in str(error.value)
