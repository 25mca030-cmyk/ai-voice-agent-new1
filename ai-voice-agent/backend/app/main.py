"""
AI Voice Agent - FastAPI Application Entrypoint
"""
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

try:
    from .config import settings, BASE_DIR
    from .routers import (
        voice_router,
        chat_router,
        leads_router,
        conversations_router,
        settings_router,
        ws_router
    )
except ImportError:
    from backend.app.config import settings, BASE_DIR
    from backend.app.routers import (
        voice_router,
        chat_router,
        leads_router,
        conversations_router,
        settings_router,
        ws_router
    )

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("aura_app")

app = FastAPI(
    title=settings.APP_NAME,
    description="Multi-Voice Multilingual Conversational AI Voice Agent with STT, GPT-4.1 LLM, TTS, Supabase and Lead Generation.",
    version="1.0.0"
)

# CORS Middleware setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(voice_router)
app.include_router(chat_router)
app.include_router(leads_router)
app.include_router(conversations_router)
app.include_router(settings_router)
app.include_router(ws_router)

# Health Check
@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "online",
        "app_name": settings.APP_NAME,
        "openai_configured": bool(settings.OPENAI_API_KEY),
        "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_KEY),
        "default_voice": settings.DEFAULT_VOICE,
        "stt_model": settings.STT_MODEL_SIZE
    }

# Mount Frontend Static Assets
frontend_dir = BASE_DIR / "frontend"
if frontend_dir.exists():
    app.mount("/css", StaticFiles(directory=str(frontend_dir / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(frontend_dir / "js")), name="js")

    @app.get("/")
    def serve_frontend():
        return FileResponse(frontend_dir / "index.html")

    @app.get("/{catchall:path}")
    def serve_spa(catchall: str):
        # Allow API routes to pass through, otherwise serve index.html for SPA
        file_path = frontend_dir / catchall
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(frontend_dir / "index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
