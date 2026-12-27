"""
Twilio integration.

Wraps outbound call initiation via Twilio Programmable Voice.
Webhook signature validation is handled here.

Credentials are read from settings. If TWILIO_ACCOUNT_SID is not set,
calling any method raises TwilioConfigurationError immediately.
"""

import hmac
import hashlib
import base64
import time

from app.core.config import settings


class TwilioConfigurationError(RuntimeError):
    pass


class TwilioError(RuntimeError):
    pass


class TwilioUncertainError(TwilioError):
    """The create-call request may have reached Twilio, so it must not be retried."""


def _require_credentials() -> tuple[str, str, str, str]:
    sid = settings.TWILIO_ACCOUNT_SID
    token = settings.TWILIO_AUTH_TOKEN
    from_number = settings.TWILIO_FROM_NUMBER
    ngrok_url = settings.TWILIO_NGROK_URL
    if not all([sid, token, from_number, ngrok_url]):
        raise TwilioConfigurationError(
            "Twilio is not configured. Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, "
            "TWILIO_FROM_NUMBER, and TWILIO_NGROK_URL in backend/.env."
        )
    return sid, token, from_number, ngrok_url


def initiate_call(to_number: str, call_session_id: int) -> str:
    """
    Place an outbound call to `to_number`.
    Returns the Twilio CallSid.
    """
    import httpx

    sid, token, from_number, ngrok_url = _require_credentials()
    if to_number.startswith("+91") and from_number.startswith("+91"):
        raise TwilioError(
            "Twilio outbound calls to India require an international, non-+91 caller ID."
        )

    voice_url = f"{ngrok_url}/api/twilio/voice/{call_session_id}"
    status_url = f"{ngrok_url}/api/twilio/status/{call_session_id}"

    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json"
    payload = {
        "To": to_number,
        "From": from_number,
        "Url": voice_url,
        "StatusCallback": status_url,
        "StatusCallbackMethod": "POST",
        "StatusCallbackEvent": "initiated ringing answered completed",
        "MachineDetection": "Disable",
        "Timeout": "30",
    }

    for attempt in range(3):
        try:
            response = httpx.post(url, data=payload, auth=(sid, token), timeout=15.0)
        except httpx.RequestError as exc:
            raise TwilioUncertainError(
                "Twilio call request outcome is unknown; check Twilio call logs before retrying."
            ) from exc
        if response.status_code in (200, 201):
            return response.json()["sid"]
        # A 429 confirms Twilio did not accept the create request. Other
        # failures and transport timeouts are ambiguous, so never retry them:
        # repeating a call-creation request could dial the respondent twice.
        if response.status_code != 429 or attempt == 2:
            if response.status_code >= 500:
                raise TwilioUncertainError(
                    "Twilio returned a server error; check Twilio call logs before retrying."
                )
            raise TwilioError(f"Twilio call failed: {response.status_code} {response.text}")
        try:
            delay = min(float(response.headers.get("Retry-After", "1")), 3.0)
        except ValueError:
            delay = 1.0
        time.sleep(max(delay, 0.0))

    raise TwilioError("Twilio rate limit retry limit reached.")


def validate_signature(
    auth_token: str,
    twilio_signature: str,
    url: str,
    params: dict,
) -> bool:
    """
    Validate a Twilio webhook request signature.
    https://www.twilio.com/docs/usage/security#validating-signatures-from-twilio
    """
    s = url
    for key in sorted(params.keys()):
        s += key + params[key]
    mac = hmac.new(auth_token.encode("utf-8"), s.encode("utf-8"), hashlib.sha1)
    expected = base64.b64encode(mac.digest()).decode()
    return hmac.compare_digest(expected, twilio_signature)


def build_stream_twiml(call_session_id: int, ngrok_url: str) -> str:
    """Build a bidirectional Twilio Media Stream with a signed call token."""
    ws_url = ngrok_url.replace("https://", "wss://").replace("http://", "ws://")
    stream_url = f"{ws_url}/api/twilio/stream/{call_session_id}"
    token = media_stream_token(call_session_id)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{stream_url}">
      <Parameter name="streamToken" value="{token}" />
    </Stream>
  </Connect>
</Response>"""


def media_stream_token(call_session_id: int) -> str:
    """Return a per-call token that cannot be guessed without the Twilio secret."""
    if not settings.TWILIO_AUTH_TOKEN:
        raise TwilioConfigurationError("TWILIO_AUTH_TOKEN is required for media streams.")
    value = f"media-stream:{call_session_id}".encode("utf-8")
    return hmac.new(settings.TWILIO_AUTH_TOKEN.encode("utf-8"), value, hashlib.sha256).hexdigest()


def validate_media_stream_token(call_session_id: int, provided_token: str) -> bool:
    try:
        expected = media_stream_token(call_session_id)
    except TwilioConfigurationError:
        return False
    return hmac.compare_digest(expected, provided_token)
