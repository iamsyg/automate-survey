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
from urllib.parse import urlencode

from app.core.config import settings


class TwilioConfigurationError(RuntimeError):
    pass


class TwilioError(RuntimeError):
    pass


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

    response = httpx.post(url, data=payload, auth=(sid, token), timeout=15.0)
    if response.status_code not in (200, 201):
        raise TwilioError(f"Twilio call failed: {response.status_code} {response.text}")

    return response.json()["sid"]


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
    """
    Build TwiML that connects Twilio to our media stream WebSocket.
    The stream endpoint receives µ-law audio which we forward to Sarvam.
    """
    ws_url = ngrok_url.replace("https://", "wss://").replace("http://", "ws://")
    stream_url = f"{ws_url}/api/twilio/stream/{call_session_id}"
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Start>
    <Stream url="{stream_url}" track="inbound_track" />
  </Start>
  <Pause length="60"/>
</Response>"""
