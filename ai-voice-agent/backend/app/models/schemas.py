"""
Data Models and Pydantic Schemas for AI Voice Agent
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class MessageItem(BaseModel):
    role: str = Field(..., description="'user', 'assistant', or 'system'")
    content: str

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    voice: Optional[str] = "nova"
    language: Optional[str] = "auto"
    enable_tts: Optional[bool] = True
    history: Optional[List[MessageItem]] = []

class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    audio_base64: Optional[str] = None
    detected_language: Optional[str] = "en"
    lead_detected: bool = False
    lead_info: Optional[Dict[str, Any]] = None

class VoiceProcessResponse(BaseModel):
    transcript: str
    reply: str
    conversation_id: str
    audio_base64: Optional[str] = None
    voice_used: str
    detected_language: str = "en"
    lead_detected: bool = False
    lead_info: Optional[Dict[str, Any]] = None
    latency_ms: int = 0

class LeadBase(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    requirement: Optional[str] = None
    budget: Optional[str] = None
    urgency: Optional[str] = "medium"
    status: Optional[str] = "New"
    qualification_score: Optional[int] = 50
    notes: Optional[str] = None
    conversation_id: Optional[str] = None

class LeadCreate(LeadBase):
    pass

class LeadUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    requirement: Optional[str] = None
    budget: Optional[str] = None
    urgency: Optional[str] = None
    status: Optional[str] = None
    qualification_score: Optional[int] = None
    notes: Optional[str] = None

class LeadResponse(LeadBase):
    id: str
    created_at: str
    updated_at: Optional[str] = None

class ConversationResponse(BaseModel):
    id: str
    title: str
    mode: str
    status: str
    language: str
    voice_used: str
    duration_seconds: int
    summary: Optional[str] = None
    caller_name: Optional[str] = None
    created_at: str
    messages: Optional[List[Dict[str, Any]]] = []

class AgentSettingsSchema(BaseModel):
    agent_name: str = "Aura AI Voice Assistant"
    llm_model: str = "gpt-4o"
    default_voice: str = "nova"
    language: str = "auto"
    system_prompt: str
    lead_capture_enabled: bool = True

class VoiceOption(BaseModel):
    id: str
    name: str
    gender: str
    description: str
    accent: str
