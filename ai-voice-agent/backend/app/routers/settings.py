"""
Agent Configuration & Voice Settings API Router
"""
import logging
from fastapi import APIRouter

try:
    from ..models.schemas import AgentSettingsSchema
    from ..services import SupabaseService, AVAILABLE_VOICES
except ImportError:
    from backend.app.models.schemas import AgentSettingsSchema
    from backend.app.services import SupabaseService, AVAILABLE_VOICES

logger = logging.getLogger("settings_router")
router = APIRouter(prefix="/api/settings", tags=["Agent Settings & Voices"])

@router.get("")
def get_agent_settings():
    """Get active system settings and available voices."""
    current_settings = SupabaseService.get_settings()
    return {
        "settings": current_settings,
        "available_voices": AVAILABLE_VOICES,
        "available_models": ["gpt-4o", "gpt-4.1", "gpt-4o-mini"],
        "available_languages": [
            {"code": "auto", "name": "Auto-Detect Language"},
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish (Español)"},
            {"code": "hi", "name": "Hindi (हिन्दी)"},
            {"code": "fr", "name": "French (Français)"},
            {"code": "de", "name": "German (Deutsch)"},
            {"code": "ja", "name": "Japanese (日本語)"},
            {"code": "ar", "name": "Arabic (العربية)"},
            {"code": "gu", "name": "Gujarati (ગુજરાતી)"}
        ]
    }

@router.post("")
def update_agent_settings(settings_data: AgentSettingsSchema):
    """Update agent prompt, default voice, LLM model, or language mode."""
    updated = SupabaseService.update_settings(settings_data.model_dump())
    return {"status": "success", "settings": updated}

@router.get("/voices")
def get_voices():
    """Get list of supported male and female voice models."""
    return AVAILABLE_VOICES
