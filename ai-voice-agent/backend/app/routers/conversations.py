"""
Conversations and Call Transcripts API Router
"""
import logging
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException

try:
    from ..services import SupabaseService
except ImportError:
    from backend.app.services import SupabaseService

logger = logging.getLogger("conversations_router")
router = APIRouter(prefix="/api/conversations", tags=["Conversations & Call Logs"])

@router.get("", response_model=List[Dict[str, Any]])
def list_conversations():
    """Get all past voice calls and chat sessions."""
    return SupabaseService.get_all_conversations()

@router.get("/{conversation_id}")
def get_conversation_details(conversation_id: str):
    """Get conversation metadata and full transcript messages."""
    history = SupabaseService.get_conversation_history(conversation_id)
    return {
        "conversation_id": conversation_id,
        "messages": history
    }
