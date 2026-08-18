import os
from pathlib import Path

# Base project directory (ai-voice-agent/)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Lightweight .env loader without requiring external python-dotenv package
def load_env_file(filepath: Path):
    if not filepath.exists() or not filepath.is_file():
        return
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                if key and key not in os.environ:
                    os.environ[key] = val
    except Exception:
        pass

# Load from .env
load_env_file(BASE_DIR / ".env")

class Settings:
    APP_NAME: str = "Aura AI Voice Agent"
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # OpenAI Settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Supabase Settings
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # Voice Settings
    # Female: nova, shimmer, alloy; Male: onyx, echo, fable
    DEFAULT_VOICE: str = os.getenv("DEFAULT_VOICE", "nova")
    DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "auto")

    # Faster-Whisper Settings
    STT_MODEL_SIZE: str = os.getenv("STT_MODEL_SIZE", "base")
    STT_DEVICE: str = os.getenv("STT_DEVICE", "cpu")
    STT_COMPUTE_TYPE: str = "int8"

    # Audio Temp Storage
    AUDIO_UPLOAD_DIR: Path = BASE_DIR / "temp_audio"

settings = Settings()

# Ensure temp audio dir exists
try:
    settings.AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
except Exception:
    pass
