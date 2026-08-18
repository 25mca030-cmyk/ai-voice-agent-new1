"""
Supabase Integration & Local SQLite/In-Memory Database Fallback Service
"""
import uuid
import json
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

try:
    from ..config import settings
except ImportError:
    from backend.app.config import settings

logger = logging.getLogger("supabase_service")

# Helper to ensure UUID string
def ensure_uuid(val: Optional[str]) -> str:
    if not val:
        return str(uuid.uuid4())
    try:
        # Validate if val is already a valid UUID
        return str(uuid.UUID(val))
    except (ValueError, AttributeError):
        # Generate a stable deterministic UUID from string if not valid UUID
        return str(uuid.uuid5(uuid.NAMESPACE_DNS, str(val)))

# In-Memory Storage for fast fallback
_memory_db = {
    "leads": [],
    "conversations": [],
    "messages": [],
    "settings": {
        "agent_name": "Aura AI Voice Assistant",
        "llm_model": "gpt-4o",
        "default_voice": "nova",
        "language": "auto",
        "system_prompt": "You are Aura, an elite, friendly, and natural AI Voice Assistant. Keep answers concise (1-3 sentences), actively ask follow-up questions to qualify leads, and speak in the user's preferred language.",
        "lead_capture_enabled": True
    }
}

class SupabaseService:
    _client = None

    @classmethod
    def get_client(cls):
        if cls._client is None and settings.SUPABASE_URL and settings.SUPABASE_KEY:
            try:
                from supabase import create_client
                cls._client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
                logger.info("Supabase client initialized successfully.")
            except Exception as e:
                logger.warning(f"Could not connect to Supabase: {e}. Using local storage.")
                cls._client = None
        return cls._client

    # ------------------ LEADS CRUD ------------------
    @classmethod
    def get_leads(cls) -> List[Dict[str, Any]]:
        client = cls.get_client()
        if client:
            try:
                res = client.table("leads").select("*").order("created_at", desc=True).execute()
                if res.data is not None:
                    normalized = []
                    for l in res.data:
                        normalized.append({
                            "id": str(l.get("id", "")),
                            "name": l.get("name") or "Anonymous Caller",
                            "email": l.get("email"),
                            "phone": l.get("phone"),
                            "company": l.get("company") or "",
                            "requirement": l.get("requirement") or "",
                            "budget": l.get("budget") or "TBD",
                            "urgency": l.get("urgency") or "medium",
                            "status": l.get("status") or l.get("qualification_status") or "New",
                            "qualification_score": l.get("qualification_score", 80),
                            "notes": l.get("notes") or "",
                            "created_at": l.get("created_at") or datetime.now(timezone.utc).isoformat()
                        })
                    return normalized
            except Exception as e:
                logger.error(f"Supabase get_leads error: {e}")
        return sorted(_memory_db["leads"], key=lambda x: x.get("created_at", ""), reverse=True)

    @classmethod
    def save_lead(cls, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        client = cls.get_client()
        lead_id = ensure_uuid(lead_data.get("id"))
        now = datetime.now(timezone.utc).isoformat()
        
        status_val = lead_data.get("status") or "New"
        req_val = lead_data.get("requirement") or ""
        if lead_data.get("budget") and lead_data.get("budget") not in req_val:
            req_val = f"{req_val} [Budget: {lead_data.get('budget')}]".strip()

        lead_payload = {
            "id": lead_id,
            "name": lead_data.get("name") or "Anonymous Caller",
            "email": lead_data.get("email"),
            "phone": lead_data.get("phone"),
            "requirement": req_val,
            "qualification_status": status_val,
            "created_at": now
        }

        if client:
            try:
                res = client.table("leads").insert(lead_payload).execute()
                if res.data:
                    return res.data[0]
            except Exception:
                try:
                    minimal = {
                        "name": lead_payload["name"],
                        "email": lead_payload["email"],
                        "phone": lead_payload["phone"],
                        "requirement": req_val,
                        "qualification_status": status_val
                    }
                    res = client.table("leads").insert(minimal).execute()
                    if res.data:
                        return res.data[0]
                except Exception as e2:
                    logger.error(f"Supabase lead save error: {e2}")

        # Local fallback cache
        _memory_db["leads"].append(lead_payload)
        return lead_payload

    @classmethod
    def update_lead(cls, lead_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        client = cls.get_client()
        if client:
            try:
                adapted = dict(updates)
                if "status" in adapted:
                    adapted["qualification_status"] = adapted["status"]
                res = client.table("leads").update(adapted).eq("id", lead_id).execute()
                if res.data:
                    return res.data[0]
            except Exception:
                pass

        for item in _memory_db["leads"]:
            if item.get("id") == lead_id:
                item.update(updates)
                return item
        return None

    @classmethod
    def delete_lead(cls, lead_id: str) -> bool:
        client = cls.get_client()
        if client:
            try:
                client.table("leads").delete().eq("id", lead_id).execute()
                return True
            except Exception as e:
                logger.error(f"Supabase delete_lead error: {e}")

        initial_len = len(_memory_db["leads"])
        _memory_db["leads"] = [item for item in _memory_db["leads"] if item.get("id") != lead_id]
        return len(_memory_db["leads"]) < initial_len

    # ------------------ CONVERSATIONS & MESSAGES ------------------
    @classmethod
    def create_or_get_conversation(cls, conv_id: Optional[str] = None, mode: str = "call", voice: str = "nova", language: str = "en") -> Dict[str, Any]:
        conv_uuid = ensure_uuid(conv_id)
        client = cls.get_client()
        if client:
            try:
                res = client.table("conversations").select("*").eq("conversation_id", conv_uuid).execute()
                if res.data and len(res.data) > 0:
                    return res.data[0]
            except Exception:
                pass

        for c in _memory_db["conversations"]:
            if c.get("id") == conv_uuid:
                return c

        new_conv = {
            "id": conv_uuid,
            "title": f"Voice Call ({datetime.now().strftime('%b %d, %H:%M')})" if mode == "call" else f"Chat Session ({datetime.now().strftime('%b %d, %H:%M')})",
            "mode": mode,
            "status": "active",
            "language": language,
            "voice_used": voice,
            "duration_seconds": 0,
            "summary": None,
            "caller_name": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        if client:
            try:
                client.table("conversations").insert({
                    "conversation_id": conv_uuid,
                    "session_id": str(uuid.uuid4())
                }).execute()
            except Exception:
                pass

        _memory_db["conversations"].append(new_conv)
        return new_conv

    @classmethod
    def add_message(cls, conversation_id: str, role: str, content: str, audio_url: Optional[str] = None, latency_ms: int = 0) -> Dict[str, Any]:
        conv_uuid = ensure_uuid(conversation_id)
        msg_id = str(uuid.uuid4())
        msg = {
            "message_id": msg_id,
            "conversation_id": conv_uuid,
            "role": role,
            "content": content,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        client = cls.get_client()
        if client:
            try:
                client.table("messages").insert(msg).execute()
            except Exception as e:
                logger.debug(f"Message insert notice: {e}")

        _memory_db["messages"].append(msg)
        return msg

    @classmethod
    def get_conversation_history(cls, conversation_id: str) -> List[Dict[str, str]]:
        """Get formatted [{role: 'user'|'assistant', content: '...'}] for LLM context."""
        conv_uuid = ensure_uuid(conversation_id)
        client = cls.get_client()
        if client:
            try:
                res = client.table("messages").select("role, content").eq("conversation_id", conv_uuid).order("created_at", desc=False).execute()
                if res.data and len(res.data) > 0:
                    return res.data
            except Exception:
                pass

        return [
            {"role": m["role"], "content": m["content"]}
            for m in _memory_db["messages"]
            if m.get("conversation_id") == conv_uuid
        ]

    @classmethod
    def get_all_conversations(cls) -> List[Dict[str, Any]]:
        client = cls.get_client()
        if client:
            try:
                res = client.table("conversations").select("*").order("created_at", desc=True).execute()
                if res.data and len(res.data) > 0:
                    return res.data
            except Exception:
                pass
        return sorted(_memory_db["conversations"], key=lambda x: x.get("created_at", ""), reverse=True)

    # ------------------ SETTINGS ------------------
    @classmethod
    def get_settings(cls) -> Dict[str, Any]:
        return _memory_db["settings"]

    @classmethod
    def update_settings(cls, new_settings: Dict[str, Any]) -> Dict[str, Any]:
        _memory_db["settings"].update(new_settings)
        return _memory_db["settings"]
