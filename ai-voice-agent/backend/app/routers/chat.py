"""
Chat API Router (ChatGPT-style text/voice chat with code formatting and lead capture)
"""
import uuid
import logging
from fastapi import APIRouter, HTTPException

try:
    from ..models.schemas import ChatRequest, ChatResponse
    from ..services import LLMService, TTSService, SupabaseService
except ImportError:
    from backend.app.models.schemas import ChatRequest, ChatResponse
    from backend.app.services import LLMService, TTSService, SupabaseService

logger = logging.getLogger("chat_router")
router = APIRouter(prefix="/api/chat", tags=["AI Chat"])

@router.post("/message", response_model=ChatResponse)
async def send_chat_message(request: ChatRequest):
    """
    Send text message, get conversational reply with follow-up questioning,
    optional TTS audio base64, and automatic lead extraction.
    """
    conv_id = request.conversation_id or str(uuid.uuid4())

    # Create/Get conversation
    SupabaseService.create_or_get_conversation(
        conv_id=conv_id,
        mode="chat",
        voice=request.voice or "nova",
        language=request.language or "en"
    )

    # Save user message
    SupabaseService.add_message(
        conversation_id=conv_id,
        role="user",
        content=request.message
    )

    # Build conversation context
    history = SupabaseService.get_conversation_history(conv_id)
    settings = SupabaseService.get_settings()
    custom_prompt = settings.get("system_prompt")

    # Generate reply with full ChatGPT intelligence
    reply_text, detected_lang = LLMService.generate_reply(
        messages=history,
        custom_system_prompt=custom_prompt,
        language=request.language or "auto",
        mode="chat"
    )

    # Save assistant message
    SupabaseService.add_message(
        conversation_id=conv_id,
        role="assistant",
        content=reply_text
    )

    # Optional TTS audio synthesis
    audio_base64 = None
    if request.enable_tts:
        # Strip long code blocks for TTS speech clarity if code is present
        spoken_text = reply_text
        if "```" in spoken_text:
            # Speak introductory sentence before code block
            parts = spoken_text.split("```")
            spoken_text = parts[0].strip() or "Here is the code you requested."
        audio_base64 = TTSService.synthesize_speech_base64(
            text=spoken_text,
            voice=request.voice
        )

    # Lead Extraction & Supabase Sync
    lead_info = LLMService.extract_lead_info(history + [{"role": "assistant", "content": reply_text}])
    lead_detected = lead_info.get("lead_detected", False)
    if lead_detected or lead_info.get("email") or lead_info.get("phone") or lead_info.get("name"):
        lead_info["conversation_id"] = conv_id
        SupabaseService.save_lead(lead_info)

    return ChatResponse(
        reply=reply_text,
        conversation_id=conv_id,
        audio_base64=audio_base64,
        detected_language=detected_lang,
        lead_detected=lead_detected,
        lead_info=lead_info if lead_detected else None
    )
