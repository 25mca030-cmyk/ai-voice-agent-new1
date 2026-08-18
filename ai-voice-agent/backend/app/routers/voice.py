"""
Voice Processing API Router (Calling, STT, LLM, TTS Pipeline)
"""
import time
import uuid
import logging
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import Response

try:
    from ..models.schemas import VoiceProcessResponse
    from ..services import STTService, TTSService, LLMService, SupabaseService
except ImportError:
    from backend.app.models.schemas import VoiceProcessResponse
    from backend.app.services import STTService, TTSService, LLMService, SupabaseService

logger = logging.getLogger("voice_router")
router = APIRouter(prefix="/api/voice", tags=["Voice Agent Calling"])

@router.post("/process", response_model=VoiceProcessResponse)
async def process_voice_call(
    audio: UploadFile = File(...),
    conversation_id: Optional[str] = Form(None),
    voice: Optional[str] = Form("nova"),
    language: Optional[str] = Form("auto")
):
    """
    Core Voice Pipeline:
    1. Receive user speech audio stream
    2. Transcribe using Faster-Whisper (STT)
    3. Generate intelligent conversational reply with follow-up question via GPT-4.1 / GPT-4o
    4. Synthesize speech using OpenAI TTS in selected male/female voice
    5. Detect & extract lead qualification information to Supabase
    """
    start_time = time.time()
    conv_id = conversation_id or str(uuid.uuid4())

    try:
        audio_bytes = await audio.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed reading audio file: {e}")

    # 1. Speech-to-Text (STT)
    transcript, detected_lang = STTService.transcribe_audio_bytes(
        audio_bytes=audio_bytes,
        filename=audio.filename or "voice_input.wav"
    )

    if not transcript:
        transcript = "[Silence or inaudible audio]"

    # Initialize/get conversation
    SupabaseService.create_or_get_conversation(
        conv_id=conv_id,
        mode="call",
        voice=voice,
        language=detected_lang
    )

    # Save user message
    SupabaseService.add_message(
        conversation_id=conv_id,
        role="user",
        content=transcript
    )

    # 2. Get history & Generate LLM reply with proactive follow-up question
    history = SupabaseService.get_conversation_history(conv_id)
    settings = SupabaseService.get_settings()
    custom_prompt = settings.get("system_prompt")

    reply_text, _ = LLMService.generate_reply(
        messages=history,
        custom_system_prompt=custom_prompt,
        language=language if language != "auto" else detected_lang,
        mode="call"
    )

    # Save assistant reply
    latency_ms = int((time.time() - start_time) * 1000)
    SupabaseService.add_message(
        conversation_id=conv_id,
        role="assistant",
        content=reply_text,
        latency_ms=latency_ms
    )

    # 3. Text-to-Speech (TTS)
    audio_base64 = TTSService.synthesize_speech_base64(
        text=reply_text,
        voice=voice
    )

    # 4. Lead Extraction & Supabase Sync
    lead_info = LLMService.extract_lead_info(history + [{"role": "assistant", "content": reply_text}])
    lead_detected = lead_info.get("lead_detected", False)
    
    if lead_detected or lead_info.get("email") or lead_info.get("phone") or lead_info.get("name"):
        lead_info["conversation_id"] = conv_id
        SupabaseService.save_lead(lead_info)

    total_latency = int((time.time() - start_time) * 1000)

    return VoiceProcessResponse(
        transcript=transcript,
        reply=reply_text,
        conversation_id=conv_id,
        audio_base64=audio_base64,
        voice_used=voice,
        detected_language=detected_lang,
        lead_detected=lead_detected,
        lead_info=lead_info if lead_detected else None,
        latency_ms=total_latency
    )

@router.get("/tts/preview")
def preview_tts_voice(voice: str = "nova", text: Optional[str] = None):
    """Generate sample audio preview for voice selection."""
    sample_text = text or f"Hello, I am using the {voice.capitalize()} voice. How may I assist your business today?"
    audio_bytes = TTSService.synthesize_speech(text=sample_text, voice=voice)
    if not audio_bytes:
        raise HTTPException(status_code=500, detail="TTS synthesis failed or OpenAI API key not configured.")
    return Response(content=audio_bytes, media_type="audio/mpeg")
