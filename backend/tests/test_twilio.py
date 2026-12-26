from unittest.mock import MagicMock, patch
from datetime import datetime, timezone

with patch.dict(
    "os.environ",
    {
        "DATABASE_URL": "postgresql://test:test@localhost:5432/test_db",
        "FRONTEND_ORIGIN": "http://localhost:5173",
        "SARVAM_API_KEY": "",
        "TWILIO_ACCOUNT_SID": "",
        "TWILIO_AUTH_TOKEN": "",
        "TWILIO_FROM_NUMBER": "",
        "TWILIO_NGROK_URL": "",
    },
):
    from app.main import app
    from app.core.database import get_db

from fastapi.testclient import TestClient
from fastapi import HTTPException
from app.models.call import CallSession, CallStatus, CallType

client = TestClient(app, raise_server_exceptions=False)
NOW = datetime(2026, 12, 26, 12, 0, 0, tzinfo=timezone.utc)


def make_call(**kwargs):
    defaults = dict(
        id=1, survey_id=1, respondent_id=1, respondent_group_id=None,
        call_type=CallType.survey, scheduled_at=NOW,
        status=CallStatus.scheduled, provider="twilio",
        provider_call_id=None, started_at=None, completed_at=None,
        failure_reason=None, created_at=NOW,
    )
    defaults.update(kwargs)
    c = MagicMock(spec=CallSession)
    for k, v in defaults.items():
        setattr(c, k, v)
    return c


def db_override():
    yield MagicMock()


# ── get_call_provider ─────────────────────────────────────────────────────────

def test_get_call_provider_returns_mock_when_no_credentials():
    from app.services.call_provider import get_call_provider, MockCallProvider
    provider = get_call_provider()
    assert isinstance(provider, MockCallProvider)


def test_get_call_provider_returns_twilio_when_configured():
    from app.services.call_provider import get_call_provider, TwilioCallProvider
    with patch("app.services.call_provider.settings") as mock_settings:
        mock_settings.TWILIO_ACCOUNT_SID = "ACfake"
        mock_settings.TWILIO_AUTH_TOKEN = "fake_token"
        provider = get_call_provider()
    assert isinstance(provider, TwilioCallProvider)


def test_mock_provider_returns_id():
    from app.services.call_provider import MockCallProvider
    provider = MockCallProvider()
    result = provider.initiate(42)
    assert result.startswith("mock-42-")


def test_twilio_provider_raises_without_number():
    from app.services.call_provider import TwilioCallProvider
    provider = TwilioCallProvider()
    try:
        provider.initiate(1, to_number=None)
        assert False, "Should have raised"
    except ValueError:
        pass


# ── is_twilio_configured ──────────────────────────────────────────────────────

def test_is_twilio_configured_false():
    from app.services.call_provider import is_twilio_configured
    assert is_twilio_configured() is False


# ── POST /api/twilio/test-call ────────────────────────────────────────────────

def test_test_call_no_twilio_configured():
    def db_scheduled():
        db = MagicMock()
        db.get.return_value = make_call(status=CallStatus.scheduled)
        yield db

    app.dependency_overrides[get_db] = db_scheduled
    resp = client.post("/api/twilio/test-call", json={
        "call_session_id": 1,
        "consented_number": "+919999999999",
    })
    app.dependency_overrides.clear()
    # Without Twilio configured raises TwilioConfigurationError → 503
    assert resp.status_code == 503


def test_test_call_call_not_found():
    def db_none():
        db = MagicMock()
        db.get.return_value = None
        yield db

    app.dependency_overrides[get_db] = db_none
    resp = client.post("/api/twilio/test-call", json={
        "call_session_id": 999,
        "consented_number": "+919999999999",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 404


def test_test_call_already_in_progress():
    def db_active():
        db = MagicMock()
        db.get.return_value = make_call(status=CallStatus.in_progress)
        yield db

    app.dependency_overrides[get_db] = db_active
    resp = client.post("/api/twilio/test-call", json={
        "call_session_id": 1,
        "consented_number": "+919999999999",
    })
    app.dependency_overrides.clear()
    assert resp.status_code == 409


# ── Twilio signature validation ───────────────────────────────────────────────

def test_validate_signature():
    from app.integrations.twilio_client import validate_signature
    import hmac, hashlib, base64

    token = "test_token"
    url = "https://example.com/webhook"
    params = {"CallSid": "CA123", "CallStatus": "completed"}
    s = url + "CallSid" + "CA123" + "CallStatus" + "completed"
    mac = hmac.new(token.encode(), s.encode(), hashlib.sha1)
    expected_sig = base64.b64encode(mac.digest()).decode()

    assert validate_signature(token, expected_sig, url, params) is True
    assert validate_signature(token, "wrongsig", url, params) is False


# ── Audio conversion helpers ──────────────────────────────────────────────────

def test_mulaw_to_wav_roundtrip():
    """Convert silence to µ-law and back — should not raise."""
    try:
        import audioop
    except ModuleNotFoundError:
        import audioop_lts as audioop
    from app.api.twilio_webhooks import _mulaw_to_wav, _wav_to_mulaw, _pcm_to_wav

    silence_pcm = b"\x00\x00" * 8000  # 1 sec silence at 16kHz
    wav = _pcm_to_wav(silence_pcm, sample_rate=16000)
    mulaw = _wav_to_mulaw(wav)
    wav2 = _mulaw_to_wav(mulaw)
    assert len(wav2) > 44  # has WAV header + data
