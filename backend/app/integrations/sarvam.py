"""
Sarvam AI integration.

Wraps three Sarvam APIs:
  - Saaras v4                  : Speech-to-Text
  - Bulbul v4 Flash            : Text-to-Speech
  - Sarvam-105B Conversations  : LLM conversation

All calls are replaceable via the service interface. If SARVAM_API_KEY is not
set the client raises ConfigurationError immediately so the error surfaces
cleanly rather than failing mid-conversation.
"""

import base64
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
        timeout=30.0,
    )


def speech_to_text(audio_bytes: bytes, language_code: str = "en-IN") -> str:
    """Convert browser-recorded WebM audio to text using Sarvam speech-to-text."""
    with _client() as client:
        response = client.post(
            "/speech-to-text",
            files={"file": ("audio.webm", audio_bytes, "audio/webm")},
            data={"model": "saaras:v4", "language_code": language_code},
        )
        if response.status_code != 200:
            raise SarvamError(f"STT failed: {response.status_code} {response.text}")
        return response.json().get("transcript", "")


def generate_response(messages: list[dict], system_prompt: str) -> str:
    """Generate a conversational response using Sarvam-105B Conversations."""
    with _client() as client:
        payload = {
            "model": "sarvam-105b-conversations",
            "messages": [{"role": "system", "content": system_prompt}] + messages,
            "temperature": 0.3,
            "max_tokens": 300,
        }
        response = client.post("/v2/chat/completions", json=payload)
        if response.status_code != 200:
            raise SarvamError(f"LLM failed: {response.status_code} {response.text}")
        return response.json()["choices"][0]["message"]["content"].strip()


def text_to_speech(text: str, language_code: str = "en-IN") -> bytes:
    """Convert text to speech audio using Sarvam Bulbul v4 Flash. Returns WAV bytes."""
    with _client() as client:
        payload = {
            "inputs": [text],
            "target_language_code": language_code,
            "speaker": "shubh_enhi_ads",
            "model": "bulbul:v4-flash",
        }
        response = client.post("/text-to-speech", json=payload)
        if response.status_code != 200:
            raise SarvamError(f"TTS failed: {response.status_code} {response.text}")
        audios = response.json().get("audios", [])
        if not audios:
            raise SarvamError("TTS returned no audio data")
        return base64.b64decode(audios[0])
