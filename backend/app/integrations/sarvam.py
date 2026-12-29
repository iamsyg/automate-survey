"""
Sarvam AI integration.

Wraps three Sarvam APIs:
  - Saaras v4                  : Speech-to-Text
  - Bulbul v4 Flash            : Text-to-Speech
  - Mayura v1                  : text translation
  - Sarvam-105B Conversations  : LLM conversation

All calls are replaceable via the service interface. If SARVAM_API_KEY is not
set the client raises ConfigurationError immediately so the error surfaces
cleanly rather than failing mid-conversation.
"""

import base64
import binascii
import time
import httpx
from app.core.config import settings


class SarvamConfigurationError(RuntimeError):
    pass


class SarvamError(RuntimeError):
    pass


SARVAM_BASE_URL = "https://api.sarvam.ai"


def _client() -> httpx.Client:
    if not settings.SARVAM_API_KEY:
        raise SarvamConfigurationError(
            "SARVAM_API_KEY is not set. Add it to backend/.env to enable voice features."
        )
    return httpx.Client(
        base_url=SARVAM_BASE_URL,
        headers={"api-subscription-key": settings.SARVAM_API_KEY},
        timeout=httpx.Timeout(25.0, connect=5.0, write=15.0, pool=5.0),
    )


def _post(path: str, operation: str, **kwargs) -> httpx.Response:
    """Retry connection failures and explicit rate limits once. Never retry a read timeout."""
    with _client() as client:
        for attempt in range(2):
            try:
                response = client.post(path, **kwargs)
            except (httpx.ConnectError, httpx.ConnectTimeout):
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                raise SarvamError(f"{operation} could not connect to Sarvam.") from None
            except httpx.HTTPError:
                raise SarvamError(f"{operation} could not reach Sarvam in time.") from None
            if response.status_code == 429 and attempt == 0:
                try:
                    delay = min(2.0, max(0.5, float(response.headers.get("Retry-After", "0.5"))))
                except ValueError:
                    delay = 0.5
                time.sleep(delay)
                continue
            if not response.is_success:
                # Provider bodies may contain user data or credentials.
                raise SarvamError(f"{operation} failed with HTTP {response.status_code}.")
            return response
    raise SarvamError(f"{operation} failed.")


def _json(response: httpx.Response, operation: str) -> dict:
    try:
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError()
        return payload
    except (ValueError, TypeError):
        raise SarvamError(f"{operation} returned an invalid response.") from None


def speech_to_text(audio_bytes: bytes, language_code: str = "en-IN") -> str:
    """Convert browser-recorded WebM audio to text using Sarvam speech-to-text."""
    response = _post(
        "/speech-to-text", "STT",
        files={"file": ("audio.webm", audio_bytes, "audio/webm")},
        data={"model": "saaras:v4", "language_code": language_code},
    )
    transcript = _json(response, "STT").get("transcript")
    if not isinstance(transcript, str):
        raise SarvamError("STT returned an invalid transcript.")
    return transcript


def translate_text(text: str, source: str, target: str, *, mode: str = "modern-colloquial") -> str:
    """Translate with Mayura, respecting its 1,000 character request limit."""
    if not text.strip() or source == target:
        return text
    parts = []
    remaining = text.strip()
    while remaining:
        if len(remaining) <= 1000:
            part, remaining = remaining, ""
        else:
            split_at = max(remaining.rfind(" ", 0, 1001), remaining.rfind("\n", 0, 1001))
            if split_at <= 0:
                raise SarvamError("Translation input contains a word longer than the API limit.")
            part, remaining = remaining[:split_at], remaining[split_at:].lstrip()
        payload = {
            "input": part,
            "source_language_code": source,
            "target_language_code": target,
            "model": "mayura:v1",
            "mode": mode,
        }
        translated = _json(_post("/translate", "Translation", json=payload), "Translation").get("translated_text")
        if not isinstance(translated, str) or not translated.strip():
            raise SarvamError("Translation returned invalid text.")
        parts.append(translated.strip())
    return " ".join(parts)


def generate_response(messages: list[dict], system_prompt: str) -> str:
    """Generate a conversational response using Sarvam-105B Conversations."""
    payload = {
        "model": "sarvam-105b-conversations",
        "messages": [{"role": "system", "content": system_prompt}] + messages,
        "temperature": 0.3,
        "max_tokens": 300,
    }
    data = _json(_post("/v2/chat/completions", "LLM", json=payload), "LLM")
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError):
        raise SarvamError("LLM returned an invalid response.") from None


def text_to_speech(text: str, language_code: str = "en-IN") -> bytes:
    """Convert text to speech audio using Sarvam Bulbul v4 Flash. Returns WAV bytes."""
    payload = {
        "text": text,
        "language_code": language_code,
        "speaker": "shubh_enhi_ads",
        "model": "bulbul:v4-flash",
    }
    audios = _json(_post("/text-to-speech", "TTS", json=payload), "TTS").get("audios")
    try:
        if not isinstance(audios, list) or not audios:
            raise ValueError()
        return base64.b64decode(audios[0], validate=True)
    except (ValueError, TypeError, binascii.Error):
        raise SarvamError("TTS returned invalid audio data.") from None
