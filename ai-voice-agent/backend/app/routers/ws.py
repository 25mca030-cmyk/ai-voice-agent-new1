"""
WebSocket Router for Real-Time Bidirectional Voice Calling
"""
import json
import base64
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

try:
    from ..services import STTService, TTSService, LLMService, SupabaseService
except ImportError:
    from backend.app.services import STTService, TTSService, LLMService, SupabaseService

logger = logging.getLogger("ws_router")
router = APIRouter(tags=["WebSocket Voice Stream"])

@router.websocket("/ws/call")
async def websocket_call_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time live calling:
    1. Client sends audio chunk base64 / text
    2. Server streams back real-time status updates, STT transcript, LLM reply, and synthesized TTS audio
    """
    await websocket.accept()
    conv_id = None
    voice = "nova"
    language = "auto"

    try:
        while True:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
            event_type = data.get("event")

            if event_type == "start_call":
                conv_id = data.get("conversation_id")
                voice = data.get("voice", "nova")
                language = data.get("language", "auto")
                
                SupabaseService.create_or_get_conversation(
                    conv_id=conv_id,
                    mode="call",
                    voice=voice,
                    language=language
                )
                await websocket.send_json({
                    "event": "call_connected",
                    "conversation_id": conv_id,
                    "status": "connected"
                })

            elif event_type == "audio_chunk":
                audio_base64 = data.get("audio_data")
                if not audio_base64:
                    continue

                audio_bytes = base64.b64decode(audio_base64)
                
                await websocket.send_json({"event": "status", "status": "transcribing"})
                
                # STT
                transcript, detected_lang = STTService.transcribe_audio_bytes(audio_bytes)
                if not transcript:
                    await websocket.send_json({"event": "status", "status": "listening"})
                    continue

                await websocket.send_json({
                    "event": "transcript",
                    "role": "user",
                    "content": transcript,
                    "detected_language": detected_lang
                })

                # Save user message
                SupabaseService.add_message(conv_id, "user", transcript)

                # LLM
                await websocket.send_json({"event": "status", "status": "thinking"})
                history = SupabaseService.get_conversation_history(conv_id)
                settings = SupabaseService.get_settings()
                
                reply_text, _ = LLMService.generate_reply(
                    messages=history,
                    custom_system_prompt=settings.get("system_prompt"),
                    language=language if language != "auto" else detected_lang
                )

                SupabaseService.add_message(conv_id, "assistant", reply_text)

                await websocket.send_json({
                    "event": "transcript",
                    "role": "assistant",
                    "content": reply_text
                })

                # TTS
                await websocket.send_json({"event": "status", "status": "speaking"})
                audio_out = TTSService.synthesize_speech_base64(reply_text, voice=voice)

                # Lead check
                lead_info = LLMService.extract_lead_info(history + [{"role": "assistant", "content": reply_text}])
                lead_detected = lead_info.get("lead_detected", False)
                if lead_detected:
                    lead_info["conversation_id"] = conv_id
                    SupabaseService.save_lead(lead_info)

                await websocket.send_json({
                    "event": "audio_reply",
                    "audio_base64": audio_out,
                    "reply_text": reply_text,
                    "lead_detected": lead_detected,
                    "lead_info": lead_info if lead_detected else None
                })

                await websocket.send_json({"event": "status", "status": "idle"})

            elif event_type == "end_call":
                await websocket.send_json({"event": "call_ended", "status": "ended"})
                break

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected.")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"event": "error", "message": str(e)})
        except Exception:
            pass
