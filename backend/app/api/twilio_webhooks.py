"""
Twilio webhook and media stream endpoints.

POST /api/twilio/voice/{call_id}       — TwiML response (Twilio calls this when call connects)
POST /api/twilio/status/{call_id}      — call status callback
WS   /api/twilio/stream/{call_id}      — media stream WebSocket (bidirectional audio)
POST /api/twilio/test-call             — initiate a test call to an authorised number
"""

import base64
import json
import struct
from datetime import datetime, timezone

try:
    import audioop
except ModuleNotFoundError:
    import audioop_lts as audioop  # Python 3.13+ backport

from fastapi import APIRouter, Depends, Form, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.integrations import twilio_client
from app.integrations.sarvam import speech_to_text, text_to_speech, SarvamConfigurationError
from app.models.call import CallSession, CallStatus
from app.models.respondent import Respondent
from app.services.call_provider import TwilioCallProvider
from app.services import voice_service
from app.models.voice_session import ConversationState, VoiceSessionStatus

router = APIRouter(prefix="/api/twilio", tags=["twilio"])

MULAW_SAMPLE_RATE = 8000  # Twilio sends 8kHz µ-law


# ── Helpers ──────────────────────────────────────────────────────────────────

def _get_call_or_404(db: Session, call_id: int) -> CallSession:
    call = db.get(CallSession, call_id)
    if not call:
        raise HTTPException(status_code=404, detail=f"Call {call_id} not found")
    return call


def _validate_twilio_signature(request: Request, twilio_signature: str, params: dict) -> None:
    if not settings.TWILIO_AUTH_TOKEN:
        return  # Skip validation when Twilio not configured (dev/test)
    url = str(request.url)
    if not twilio_client.validate_signature(settings.TWILIO_AUTH_TOKEN, twilio_signature, url, params):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature.")


# ── TwiML voice endpoint ──────────────────────────────────────────────────────

@router.post("/voice/{call_id}", response_class=Response)
async def twilio_voice(
    call_id: int,
    request: Request,
    x_twilio_signature: str = Header(default=""),
    db: Session = Depends(get_db),
):
    """
    Twilio calls this URL when the recipient picks up.
    Returns TwiML that starts the media stream WebSocket.
    """
    form = dict(await request.form())
    _validate_twilio_signature(request, x_twilio_signature, form)

    call = _get_call_or_404(db, call_id)
    call.status = CallStatus.in_progress
    call.started_at = datetime.now(timezone.utc)
    db.commit()

    if not settings.TWILIO_NGROK_URL:
        twiml = '<?xml version="1.0" encoding="UTF-8"?><Response><Say>Survey system not configured.</Say><Hangup/></Response>'
    else:
        twiml = twilio_client.build_stream_twiml(call_id, settings.TWILIO_NGROK_URL)

    return Response(content=twiml, media_type="application/xml")


# ── Status callback ───────────────────────────────────────────────────────────

@router.post("/status/{call_id}")
async def twilio_status(
    call_id: int,
    request: Request,
    x_twilio_signature: str = Header(default=""),
    db: Session = Depends(get_db),
):
    """
    Twilio posts call status events here.
    Maps Twilio statuses to our CallStatus enum.
    """
    form = dict(await request.form())
    _validate_twilio_signature(request, x_twilio_signature, form)

    call = _get_call_or_404(db, call_id)
    twilio_status_value = form.get("CallStatus", "").lower()

    status_map = {
        "queued": CallStatus.initiated,
        "ringing": CallStatus.ringing,
        "in-progress": CallStatus.in_progress,
        "completed": CallStatus.completed,
        "busy": CallStatus.failed,
        "no-answer": CallStatus.failed,
        "canceled": CallStatus.cancelled,
        "failed": CallStatus.failed,
    }

    new_status = status_map.get(twilio_status_value)
    if new_status:
        call.status = new_status
        if new_status in (CallStatus.completed, CallStatus.failed, CallStatus.cancelled):
            call.completed_at = datetime.now(timezone.utc)
        if new_status == CallStatus.failed:
            call.failure_reason = f"Twilio status: {twilio_status_value}"

    db.commit()
    return {"received": True}


# ── Media stream WebSocket ────────────────────────────────────────────────────

@router.websocket("/stream/{call_id}")
async def twilio_stream(call_id: int, websocket: WebSocket, db: Session = Depends(get_db)):
    """
    Twilio Media Streams WebSocket.

    Twilio sends JSON messages with base64-encoded µ-law audio payload.
    We:
      1. Accumulate audio chunks into ~1s buffers
      2. Convert µ-law → PCM → WAV bytes
      3. Send to Sarvam STT
      4. Run through voice state machine
      5. Send TTS audio back to Twilio as µ-law
    """
    await websocket.accept()
    audio_buffer: bytearray = bytearray()
    stream_sid: str | None = None

    # Create or find a voice session for this call
    call = db.get(CallSession, call_id)
    if not call:
        await websocket.close()
        return

    # Create a voice session linked to this call's survey
    try:
        v_session = voice_service.create_voice_session(db, call.survey_id)
    except Exception:
        await websocket.close()
        return

    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)
            event = data.get("event")

            if event == "connected":
                continue

            if event == "start":
                stream_sid = data.get("start", {}).get("streamSid")
                # Send initial greeting as speech
                greeting = voice_service.get_initial_agent_text(v_session)
                try:
                    audio_bytes = text_to_speech(greeting, v_session.language)
                    mulaw_audio = _wav_to_mulaw(audio_bytes)
                    await _send_audio(websocket, stream_sid, mulaw_audio)
                except SarvamConfigurationError:
                    pass
                continue

            if event == "media":
                payload = data.get("media", {}).get("payload", "")
                chunk = base64.b64decode(payload)
                audio_buffer.extend(chunk)

                # Process every ~1 second of audio (8000 samples/sec µ-law = 8000 bytes/sec)
                if len(audio_buffer) >= 8000:
                    chunk_bytes = bytes(audio_buffer[:8000])
                    audio_buffer = audio_buffer[8000:]

                    wav_bytes = _mulaw_to_wav(chunk_bytes)
                    result = voice_service.process_turn(db, v_session, wav_bytes)

                    if result.get("agent_audio"):
                        mulaw_out = _wav_to_mulaw(result["agent_audio"])
                        await _send_audio(websocket, stream_sid, mulaw_out)

                    if result.get("completed") or result.get("error"):
                        # Hang up
                        await websocket.send_text(json.dumps({
                            "event": "clear",
                            "streamSid": stream_sid,
                        }))
                        break
                continue

            if event == "stop":
                break

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        # Mark call completed if still in progress
        try:
            call = db.get(CallSession, call_id)
            if call and call.status == CallStatus.in_progress:
                call.status = CallStatus.completed
                call.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass


# ── Test call endpoint ────────────────────────────────────────────────────────

class TestCallRequest(BaseModel):
    call_session_id: int
    consented_number: str  # Must be a Twilio-verified number for trial accounts


@router.post("/test-call")
def initiate_test_call(data: TestCallRequest, db: Session = Depends(get_db)):
    """
    Initiate a test outbound call to a consented/verified number.
    Only available when Twilio is configured.
    """
    from app.integrations.twilio_client import TwilioConfigurationError, initiate_call

    call = db.get(CallSession, data.call_session_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call session not found.")
    if call.status != CallStatus.scheduled:
        raise HTTPException(status_code=409, detail="Only scheduled calls can be initiated.")

    try:
        provider_call_id = initiate_call(data.consented_number, data.call_session_id)
        call.provider = "twilio"
        call.provider_call_id = provider_call_id
        call.status = CallStatus.initiated
        call.started_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(call)
        return {"call_id": call.id, "provider_call_id": provider_call_id, "status": call.status}
    except TwilioConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        call.status = CallStatus.failed
        call.failure_reason = str(exc)[:2000]
        call.completed_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=502, detail=f"Call initiation failed: {exc}")


# ── Audio conversion helpers ──────────────────────────────────────────────────

def _mulaw_to_wav(mulaw_bytes: bytes) -> bytes:
    """Convert 8kHz µ-law bytes to 16kHz PCM WAV bytes for Sarvam STT."""
    # Decode µ-law to linear PCM
    pcm_8k = audioop.ulaw2lin(mulaw_bytes, 2)
    # Upsample from 8kHz to 16kHz
    pcm_16k, _ = audioop.ratecv(pcm_8k, 2, 1, 8000, 16000, None)
    return _pcm_to_wav(pcm_16k, sample_rate=16000)


def _wav_to_mulaw(wav_bytes: bytes) -> bytes:
    """Convert WAV bytes to 8kHz µ-law for Twilio."""
    pcm = _wav_to_pcm(wav_bytes)
    # Downsample to 8kHz
    pcm_8k, _ = audioop.ratecv(pcm, 2, 1, 16000, 8000, None)
    return audioop.lin2ulaw(pcm_8k, 2)


def _pcm_to_wav(pcm: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw PCM bytes in a WAV header."""
    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = len(pcm)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE",
        b"fmt ", 16, 1, num_channels, sample_rate,
        byte_rate, block_align, bits_per_sample,
        b"data", data_size,
    )
    return header + pcm


def _wav_to_pcm(wav_bytes: bytes) -> bytes:
    """Strip WAV header and return raw PCM bytes."""
    # Find "data" chunk
    idx = wav_bytes.find(b"data")
    if idx == -1:
        return wav_bytes
    return wav_bytes[idx + 8:]


async def _send_audio(websocket: WebSocket, stream_sid: str | None, mulaw_bytes: bytes) -> None:
    """Send µ-law audio back to Twilio over the media stream."""
    if not stream_sid:
        return
    payload = base64.b64encode(mulaw_bytes).decode()
    await websocket.send_text(json.dumps({
        "event": "media",
        "streamSid": stream_sid,
        "media": {"payload": payload},
    }))
