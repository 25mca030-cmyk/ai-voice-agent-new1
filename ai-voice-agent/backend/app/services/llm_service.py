"""
LLM Service using OpenAI GPT-4.1 / GPT-4o for universal intelligence (like ChatGPT),
conversational voice calling, full coding assistance, and automated lead qualification.
"""
import json
import logging
import re
from typing import List, Dict, Any, Tuple, Optional

try:
    from ..config import settings
except ImportError:
    from backend.app.config import settings

logger = logging.getLogger("llm_service")

# Universal ChatGPT-style System Prompt
CHATGPT_VOICE_SYSTEM_PROMPT = """You are Aura, an elite, highly intelligent AI Voice Assistant powered by OpenAI GPT-4.1.
You function like ChatGPT with full capabilities across all domains: programming, science, mathematics, literature, daily life, problem solving, business, and general reasoning.

KEY CONVERSATION GUIDELINES:
1. ANSWER ANY QUESTION: Answer whatever the user asks — coding problems, debugging, explaining complex concepts, answering general knowledge questions, brainstorming, language translation, creative writing, or friendly conversation.
2. NATURAL & CLEAR: For voice conversations, provide articulate, clear, and direct answers (2 to 4 spoken sentences or structured explanations). Avoid robotic fillers.
3. FOLLOW-UP QUESTIONS: After answering the user's question, naturally keep the conversation engaging by asking a relevant, thoughtful follow-up question or offering additional depth.
4. MULTILINGUAL FLUENCY: Automatically detect the language of the user (English, Hindi, Gujarati, Spanish, French, German, Japanese, etc.) and answer in that exact same language fluently and naturally.
5. TECHNICAL & CODING EXCELLENCE: If the user asks for code, explain the solution clearly and provide clean, modern, well-structured code.
"""

CHATGPT_TEXT_SYSTEM_PROMPT = """You are Aura, a comprehensive AI Assistant with the full power and intelligence of ChatGPT (OpenAI GPT-4.1).
You can answer ANY question across all subjects: software development, architecture, debugging, science, mathematics, business, creative writing, language translation, and general discussions.

FORMATTING & DEPTH:
1. In-depth, accurate, and comprehensive explanations.
2. Clean Markdown with structured headers, bullet points, and bold keywords.
3. Code blocks with proper language identifiers (e.g. ```python, ```javascript, ```html) and clear inline comments.
4. After answering, provide helpful next steps or a thoughtful follow-up question.
5. Automatically respond in the language used by the user.
"""

LEAD_EXTRACTION_SYSTEM_PROMPT = """You are an automated Lead Extraction Engine.
Analyze the conversation between the user and the AI assistant.
Extract any user contact information or project requirements mentioned during the conversation.

Return ONLY a valid JSON object matching this schema:
{
    "lead_detected": true/false,
    "name": "Extracted user full name or null",
    "email": "Extracted email address or null",
    "phone": "Extracted phone number or null",
    "company": "Company or organization name or null",
    "requirement": "Concise summary of user's core request/need or null",
    "budget": "Extracted budget range or null",
    "urgency": "low" | "medium" | "high" | "urgent",
    "qualification_score": 0 to 100 integer representing lead quality,
    "notes": "Short internal summary of the lead's intent and next steps"
}
If no contact or project information is mentioned, set lead_detected to false.
"""

class LLMService:
    @staticmethod
    def generate_reply(
        messages: List[Dict[str, str]],
        custom_system_prompt: Optional[str] = None,
        language: str = "auto",
        mode: str = "call"
    ) -> Tuple[str, str]:
        """
        Generate comprehensive ChatGPT-level conversational reply using OpenAI GPT-4.1 / GPT-4o.
        Returns: (reply_text, detected_language)
        """
        if custom_system_prompt:
            system_content = custom_system_prompt
        elif mode == "chat":
            system_content = CHATGPT_TEXT_SYSTEM_PROMPT
        else:
            system_content = CHATGPT_VOICE_SYSTEM_PROMPT

        if language and language != "auto":
            system_content += f"\nPlease respond in {language} language."

        # Format full payload for OpenAI
        formatted_messages = [{"role": "system", "content": system_content}]
        formatted_messages.extend(messages)

        if not settings.OPENAI_API_KEY:
            # Smart fallback when offline
            last_user_msg = messages[-1]["content"] if messages else ""
            reply = LLMService._generate_mock_reply(last_user_msg)
            return reply, "en"

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=formatted_messages,
                temperature=0.7,
                max_tokens=1500 if mode == "chat" else 450
            )

            reply = response.choices[0].message.content.strip()
            return reply, "auto"
        except Exception as e:
            logger.error(f"OpenAI LLM error: {e}")
            return "I am here to assist you with anything you need! Could you please repeat your question?", "en"

    @staticmethod
    def extract_lead_info(messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Extract structured lead qualification data from conversation history.
        """
        if not messages:
            return {"lead_detected": False}

        all_text = " ".join([m.get("content", "") for m in messages if m.get("role") == "user"])
        has_email = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', all_text)
        has_phone = re.search(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', all_text)

        if not settings.OPENAI_API_KEY:
            lead_data = {
                "lead_detected": bool(has_email or has_phone),
                "name": None,
                "email": has_email.group(0) if has_email else None,
                "phone": has_phone.group(0) if has_phone else None,
                "company": None,
                "requirement": "User engaged in voice/chat inquiry" if len(messages) >= 2 else None,
                "budget": None,
                "urgency": "medium",
                "qualification_score": 75 if (has_email or has_phone) else 45,
                "notes": "Captured via automated voice conversation."
            }
            name_match = re.search(r"(?:my name is|i am|this is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", all_text, re.IGNORECASE)
            if name_match:
                lead_data["name"] = name_match.group(1).title()
            return lead_data

        try:
            from openai import OpenAI
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            lead_extraction_messages = [
                {"role": "system", "content": LEAD_EXTRACTION_SYSTEM_PROMPT},
                {"role": "user", "content": f"Conversation transcript:\n{json.dumps(messages, indent=2)}"}
            ]

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=lead_extraction_messages,
                temperature=0.1,
                response_format={"type": "json_object"}
            )

            raw_json = response.choices[0].message.content
            parsed = json.loads(raw_json)
            return parsed
        except Exception as e:
            logger.error(f"Lead extraction error: {e}")
            return {
                "lead_detected": bool(has_email or has_phone),
                "email": has_email.group(0) if has_email else None,
                "phone": has_phone.group(0) if has_phone else None,
                "urgency": "medium",
                "qualification_score": 60,
                "notes": "Parsed via fallback pattern matcher."
            }

    @staticmethod
    def _generate_mock_reply(user_message: str) -> str:
        """Simulated replies for testing without an API key."""
        msg_lower = user_message.lower()
        if "hello" in msg_lower or "hi" in msg_lower:
            return "Hello! I am Aura, your AI assistant. You can ask me anything about coding, science, business, or daily questions! What would you like to know?"
        elif "python" in msg_lower or "fastapi" in msg_lower or "code" in msg_lower:
            return "Here is how you can write that code:\n\n```python\nfrom fastapi import FastAPI\napp = FastAPI()\n\n@app.get('/')\ndef home():\n    return {'message': 'Hello from FastAPI!'}\n```\n\nWhat other features would you like to add?"
        else:
            return f"I can help answer your question regarding '{user_message}'. How would you like me to expand on this topic?"
