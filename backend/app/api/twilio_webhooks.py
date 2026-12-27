"""
Twilio webhook and media stream endpoints.

POST /api/twilio/voice/{call_id}       — TwiML response (Twilio calls this when call connects)
POST /api/twilio/status/{call_id}      — call status callback
WS   /api/twilio/stream/{call_id}      — media stream WebSocket (bidirectional audio)
POST /api/twilio/test-call             — initiate a test call to an authorised number
"""

import base64
import asyncio
import io
import json
import struct
import wave
from datetime import datetime, timezone

try:
    import audioop
except ModuleNotFoundError:
    import audioop_lts as audioop  # Python 3.13+ backport

from fastapi import APIRouter, Depends, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.integrations import twilio_client
from app.integrations.sarvam import text_to_speech
from app.models.call import CallSession, CallStatus
from app.models.respondent import Respondent, RespondentStatus
from app.models.voice_session import ConversationMessage, MessageRole, VoiceSession
from app.services import voice_service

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
        raise HTTPException(status_code=503, detail="Twilio webhook validation is not configured.")
    url = f"{settings.TWILIO_NGROK_URL.rstrip('/')}{request.url.path}"
    if request.url.query:
        url += f"?{request.url.query}"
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
    if call.status in {CallStatus.completed, CallStatus.failed, CallStatus.cancelled}:
        twiml = '<?xml version="1.0" encoding="UTF-8"?><Response><Hangup/></Response>'
        return Response(content=twiml, media_type="application/xml")
    call.status = CallStatus.in_progress
    if call.started_at is None:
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
        "answered": CallStatus.in_progress,
        "completed": CallStatus.completed,
        "busy": CallStatus.failed,
        "no-answer": CallStatus.failed,
        "rejected": CallStatus.failed,
        "canceled": CallStatus.cancelled,
        "failed": CallStatus.failed,
    }

    new_status = status_map.get(twilio_status_value)
    terminal_statuses = {CallStatus.completed, CallStatus.failed, CallStatus.cancelled}
    if new_status and call.status not in terminal_statuses:
        call.status = new_status
        if new_status == CallStatus.in_progress and call.started_at is None:
            call.started_at = datetime.now(timezone.utc)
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
    audio_buffer = bytearray()
    silence_bytes = 0
    voiced_bytes = 0
    voice_started = False
    stream_sid: str | None = None
    v_session = None

    # Create or find a voice session for this call
    call = db.get(CallSession, call_id)
    if not call or call.provider != "twilio":
        await websocket.close(code=1008)
        return

    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)
            event = data.get("event")

            if event == "connected":
                continue

            if event == "start":
                start = data.get("start", {})
                stream_sid = start.get("streamSid")
                custom = start.get("customParameters", {})
                if not twilio_client.validate_media_stream_token(call_id, custom.get("streamToken", "")):
                    await websocket.close(code=1008)
                    return
                existing_session_id = db.execute(
                    select(VoiceSession.id).where(VoiceSession.call_session_id == call.id)
                ).scalar_one_or_none()
                if v_session is not None or existing_session_id is not None:
                    await websocket.close(code=1008)
                    return
                v_session = voice_service.create_voice_session(db, call.survey_id, call_session_id=call.id)
                greeting = voice_service.get_initial_agent_text(v_session)
                db.add(ConversationMessage(session_id=v_session.id, role=MessageRole.agent, content=greeting))
                call.status = CallStatus.in_progress
                if call.started_at is None:
                    call.started_at = datetime.now(timezone.utc)
                db.commit()
                # Send initial greeting as speech
                audio_bytes = text_to_speech(greeting, v_session.language)
                await _send_audio(websocket, stream_sid, _wav_to_mulaw(audio_bytes))
                continue

            if event == "media" and v_session is not None:
                payload = data.get("media", {}).get("payload", "")
                chunk = base64.b64decode(payload)
                # Twilio frames are usually 20 ms (160 bytes) of 8 kHz µ-law.
                for offset in range(0, len(chunk), 160):
                    frame = chunk[offset:offset + 160]
                    if not frame:
                        continue
                    rms = audioop.rms(audioop.ulaw2lin(frame, 2), 2)
                    if rms >= 250:
                        voice_started = True
                        silence_bytes = 0
                        voiced_bytes += len(frame)
                        audio_buffer.extend(frame)
                    elif voice_started:
                        audio_buffer.extend(frame)
                        silence_bytes += len(frame)

                    if not voice_started or (silence_bytes < 6400 and len(audio_buffer) < 120000):
                        continue

                    if voiced_bytes < 3200:
                        audio_buffer.clear()
                        silence_bytes = 0
                        voiced_bytes = 0
                        voice_started = False
                        continue
                    result = voice_service.process_turn(db, v_session, _mulaw_to_wav(bytes(audio_buffer)))
                    audio_buffer.clear()
                    silence_bytes = 0
                    voiced_bytes = 0
                    voice_started = False
                    if result.get("agent_audio"):
                        await websocket.send_text(json.dumps({"event": "clear", "streamSid": stream_sid}))
                        await _send_audio(websocket, stream_sid, _wav_to_mulaw(result["agent_audio"]))
                    if result.get("completed") or result.get("error"):
                        await websocket.close()
                        return
                continue

            if event == "stop":
                break

    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close(code=1011)
        except Exception:
            pass


# ── Test call endpoint ────────────────────────────────────────────────────────

class TestCallRequest(BaseModel):
    call_session_id: int
    consent_confirmed: bool = False


@router.post("/test-call")
def initiate_test_call(data: TestCallRequest, db: Session = Depends(get_db)):
    """
    Initiate a test outbound call to a consented/verified number.
    Only available when Twilio is configured.
    """
    from app.integrations.twilio_client import TwilioConfigurationError, TwilioUncertainError, initiate_call

    call = db.get(CallSession, data.call_session_id)
    if not call:
        raise HTTPException(status_code=404, detail="Call session not found.")
    if call.status != CallStatus.scheduled:
        raise HTTPException(status_code=409, detail="Only scheduled calls can be initiated.")
    if not all([settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN, settings.TWILIO_FROM_NUMBER, settings.TWILIO_NGROK_URL]):
        raise HTTPException(status_code=503, detail="Twilio is not fully configured for outbound calls.")
    if not data.consent_confirmed:
        raise HTTPException(status_code=422, detail="Explicit respondent consent is required.")
    if call.respondent_id is None:
        raise HTTPException(status_code=422, detail="A test call must target one respondent.")
    respondent = db.get(Respondent, call.respondent_id)
    if respondent is None or respondent.status != RespondentStatus.active:
        raise HTTPException(status_code=422, detail="The respondent is not active.")

    try:
        call.provider = "twilio"
        call.status = CallStatus.initiated
        db.commit()
        provider_call_id = initiate_call(respondent.phone_number, data.call_session_id)
        call.provider_call_id = provider_call_id
        db.commit()
        db.refresh(call)
        return {"call_id": call.id, "provider_call_id": provider_call_id, "status": call.status}
    except TwilioConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except TwilioUncertainError as exc:
        call.status = CallStatus.initiated
        call.failure_reason = str(exc)[:2000]
        db.commit()
        raise HTTPException(status_code=502, detail=str(exc))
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
    """Convert a PCM WAV of any supported sample rate to Twilio 8 kHz µ-law."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as audio:
        channels = audio.getnchannels()
        sample_rate = audio.getframerate()
        sample_width = audio.getsampwidth()
        pcm = audio.readframes(audio.getnframes())
    if sample_width == 1:
        pcm = audioop.bias(pcm, 1, -128)
    elif sample_width != 2:
        pcm = audioop.lin2lin(pcm, sample_width, 2)
    if channels == 2:
        pcm = audioop.tomono(pcm, 2, 0.5, 0.5)
    elif channels != 1:
        raise ValueError("Twilio TTS conversion supports mono or stereo WAV audio.")
    if sample_rate != 8000:
        pcm, _ = audioop.ratecv(pcm, 2, 1, sample_rate, 8000, None)
    return audioop.lin2ulaw(pcm, 2)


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


async def _send_audio(websocket: WebSocket, stream_sid: str | None, mulaw_bytes: bytes) -> None:
    """Send paced 20 ms µ-law frames over the bidirectional media stream."""
    if not stream_sid:
        return
    for offset in range(0, len(mulaw_bytes), 160):
        payload = base64.b64encode(mulaw_bytes[offset:offset + 160]).decode()
        await websocket.send_text(json.dumps({
            "event": "media",
            "streamSid": stream_sid,
            "media": {"payload": payload},
        }))
        await asyncio.sleep(0.02)
