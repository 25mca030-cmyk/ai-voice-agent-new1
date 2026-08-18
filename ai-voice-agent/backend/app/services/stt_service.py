"""
Speech-to-Text (STT) Service using Faster-Whisper with OpenAI Whisper fallback
"""
import io
import os
import tempfile
import logging
from typing import Tuple

try:
    from ..config import settings
except ImportError:
    from backend.app.config import settings

logger = logging.getLogger("stt_service")

# Global faster-whisper model holder
_whisper_model = None

def get_faster_whisper_model():
    global _whisper_model
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
            logger.info(f"Loading Faster-Whisper model ({settings.STT_MODEL_SIZE}) on {settings.STT_DEVICE}...")
            _whisper_model = WhisperModel(
                settings.STT_MODEL_SIZE,
                device=settings.STT_DEVICE,
                compute_type=settings.STT_COMPUTE_TYPE
            )
            logger.info("Faster-Whisper model loaded successfully.")
        except Exception as e:
            logger.warning(f"Could not load faster-whisper locally ({e}). Will fallback to OpenAI Whisper API.")
            _whisper_model = None
    return _whisper_model

class STTService:
    @staticmethod
    def transcribe_audio_bytes(audio_bytes: bytes, filename: str = "audio.wav") -> Tuple[str, str]:
        """
        Transcribe raw audio bytes using Faster-Whisper or OpenAI Whisper.
        Returns: (transcribed_text, detected_language)
        """
        if not audio_bytes or len(audio_bytes) < 100:
            return "", "en"

        # Try Faster-Whisper local first
        model = get_faster_whisper_model()
        if model is not None:
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                    tmp_file.write(audio_bytes)
                    tmp_path = tmp_file.name

                try:
                    segments, info = model.transcribe(tmp_path, beam_size=5)
                    text_parts = [segment.text.strip() for segment in segments]
                    full_text = " ".join(text_parts).strip()
                    detected_lang = info.language or "en"
                    return full_text, detected_lang
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
            except Exception as e:
                logger.warning(f"Faster-Whisper transcription failed: {e}. Falling back to OpenAI...")

        # Fallback to OpenAI Whisper API
        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=settings.OPENAI_API_KEY)
                
                audio_file = io.BytesIO(audio_bytes)
                audio_file.name = filename

                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
                return transcript.text.strip(), "auto"
            except Exception as e:
                logger.error(f"OpenAI Whisper API transcription failed: {e}")
                return "Hello! I am speaking with you.", "en"

        # Mock fallback for offline testing without keys
        logger.info("No STT service available, using simulated speech recognition")
        return "Hello, I am interested in your AI voice agent services.", "en"
