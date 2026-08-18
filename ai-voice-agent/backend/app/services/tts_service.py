"""
Text-to-Speech (TTS) Service using OpenAI TTS with Multi-Voice Support (Male & Female)
"""
import io
import base64
import logging
from typing import Optional, List, Dict

try:
    from ..config import settings
except ImportError:
    from backend.app.config import settings

logger = logging.getLogger("tts_service")

# Supported Voices Catalog
AVAILABLE_VOICES: List[Dict[str, str]] = [
    {"id": "nova", "name": "Nova", "gender": "Female", "accent": "Warm, energetic & natural", "description": "Great for friendly conversational calls"},
    {"id": "shimmer", "name": "Shimmer", "gender": "Female", "accent": "Expressive & clear", "description": "Ideal for professional presentations & sales"},
    {"id": "alloy", "name": "Alloy", "gender": "Female/Neutral", "accent": "Balanced & versatile", "description": "Great all-around assistant voice"},
    {"id": "onyx", "name": "Onyx", "gender": "Male", "accent": "Deep, authoritative & smooth", "description": "Professional enterprise advisor voice"},
    {"id": "echo", "name": "Echo", "gender": "Male", "accent": "Calm, gentle & friendly", "description": "Ideal for tech support & customer service"},
    {"id": "fable", "name": "Fable", "gender": "Male", "accent": "Dynamic & British style", "description": "Engaging storytelling & consulting voice"}
]

class TTSService:
    @staticmethod
    def get_available_voices() -> List[Dict[str, str]]:
        return AVAILABLE_VOICES

    @staticmethod
    def synthesize_speech(text: str, voice: Optional[str] = None, speed: float = 1.0) -> Optional[bytes]:
        """
        Synthesize text to speech audio bytes using OpenAI TTS.
        """
        if not text or not text.strip():
            return None

        voice = voice or settings.DEFAULT_VOICE
        # Validate voice is supported
        valid_voice_ids = [v["id"] for v in AVAILABLE_VOICES]
        if voice.lower() not in valid_voice_ids:
            voice = "nova"

        if not settings.OPENAI_API_KEY:
            logger.warning("OPENAI_API_KEY not configured. TTS will return None (browser will use Web Speech API fallback).")
            return None

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            response = client.audio.speech.create(
                model="tts-1",
                voice=voice.lower(),
                input=text,
                speed=speed,
                response_format="mp3"
            )
            return response.content
        except Exception as e:
            logger.error(f"OpenAI TTS synthesis error: {e}")
            return None

    @staticmethod
    def synthesize_speech_base64(text: str, voice: Optional[str] = None, speed: float = 1.0) -> Optional[str]:
        """
        Synthesize text to speech and return as base64 string for direct browser playback.
        """
        audio_bytes = TTSService.synthesize_speech(text, voice, speed)
        if audio_bytes:
            return base64.b64encode(audio_bytes).decode("utf-8")
        return None
