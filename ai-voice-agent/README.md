# 🎙️ Aura AI Voice Agent

An end-to-end full-stack AI Voice Agent that conducts live phone-style voice conversations, works like ChatGPT for text & code discussions, automatically qualifies leads, asks smart follow-up discovery questions, supports multiple male & female voices, and stores conversations in **Supabase**.

---

## 🌟 Features

- **📞 Live Voice Calling (ChatGPT Voice / Phone Style)**:
  - Real-time animated glowing audio orb & canvas frequency spectrum analyzer.
  - Live call states: *Listening*, *Transcribing*, *Thinking*, *Speaking*.
  - Real-time transcription ticker with push-to-talk and voice turn processing.
- **💬 AI Chat & Code Assistance**:
  - ChatGPT-style markdown message stream.
  - VS Code dark syntax formatting with 1-click **Copy Code** button.
  - Text-to-Speech replay button for every message.
  - Speech-to-Text mic input in the chat box.
- **🎯 Proactive Lead Qualification**:
  - AI answers user questions concisely and actively asks follow-up questions to understand project needs, budgets, timelines, and contact info (Name, Email, Phone, Company).
  - Automatically parses lead data in real-time and populates the **Leads CRM**.
- **🗣️ Multi-Voice & Multilingual**:
  - **Female Voices**: *Nova* (Warm & Conversational), *Shimmer* (Expressive), *Alloy* (Versatile).
  - **Male Voices**: *Onyx* (Deep & Authoritative), *Echo* (Calm & Friendly), *Fable* (Dynamic).
  - **Auto-Detect Multilingual**: Supports English, Spanish, Hindi, French, German, Japanese, Arabic, Gujarati, etc.
- **🗄️ Supabase PostgreSQL Database**:
  - Complete `schema.sql` script for Supabase SQL Editor (`users`, `conversations`, `messages`, `leads`, `agent_settings`).
  - Built-in zero-config local memory/SQLite fallback so it runs immediately even before Supabase keys are configured.
- **⚡ VS Code & Developer Ready**:
  - Configured `.vscode/launch.json` for 1-click debugging in VS Code.
  - Fast single-command startup via `python run.py` or `run.bat`.

---

## 🏗️ Architecture

```
                               ┌─────────────────────────────┐
                               │  Frontend (HTML5, CSS, JS)  │
                               │  - Live Call Screen & Orb   │
                               │  - Chat + VS Code Blocks    │
                               │  - Leads CRM & Analytics    │
                               └──────────────┬──────────────┘
                                              │ (REST & WebSockets)
                                              ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                                FastAPI Backend Service                                 │
│                                                                                        │
│  [Audio Input] ──> Faster-Whisper (STT) ──> OpenAI GPT-4.1 / GPT-4o                    │
│                                                     │                                  │
│                                                     ├─> OpenAI TTS (Male/Female)       │
│                                                     │                                  │
│                                                     └─> Lead Qualification Extractor   │
└─────────────────────────────────────────────┬──────────────────────────────────────────┘
                                              │
                                              ▼
                               ┌─────────────────────────────┐
                               │  Supabase Database (Postgres)│
                               │  - Leads Table              │
                               │  - Call Transcripts         │
                               │  - Settings & Analytics     │
                               └─────────────────────────────┘
```

---

## 📁 Project Structure

```
ai-voice-agent/
├── .vscode/
│   ├── launch.json              # VS Code Python debugger configuration
│   └── tasks.json               # VS Code task runner
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app entry point & static file server
│   │   ├── config.py            # Environment configuration & settings
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py       # Pydantic request/response schemas
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── voice.py         # Voice calling & STT/TTS pipeline endpoints
│   │   │   ├── chat.py          # Text/Voice chat endpoints
│   │   │   ├── leads.py         # Lead management & CRM endpoints
│   │   │   ├── conversations.py # Conversation history endpoints
│   │   │   ├── settings.py      # Agent settings & voice catalog
│   │   │   └── ws.py            # Real-time WebSocket audio streaming
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── llm_service.py   # OpenAI GPT-4.1 conversational & lead extraction
│   │       ├── stt_service.py   # Faster-Whisper STT with fallback
│   │       ├── tts_service.py   # OpenAI TTS with male/female voice selector
│   │       └── supabase_service.py # Supabase client & SQLite fallback handler
├── database/
│   └── schema.sql               # Complete Supabase PostgreSQL schema
├── frontend/
│   ├── index.html               # Main Single Page Application UI
│   ├── css/
│   │   └── style.css            # Modern design system & audio animations
│   └── js/
│       ├── app.js               # Application state, tabs & UI events
│       ├── audio.js             # Web Audio API, visualizer & mic streaming
│       ├── api.js               # Backend REST & WebSocket communications
│       └── supabase.js          # Supabase client & auth integration
├── .env.example                 # Template for OPENAI_API_KEY, SUPABASE_URL, etc.
├── requirements.txt             # Python dependencies
├── run.py                       # Python cross-platform runner script
├── run.bat                      # Windows 1-click batch runner
└── README.md                    # Documentation
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies

Ensure Python 3.10+ is installed, then run:

```bash
pip install -r requirements.txt
```

### 2. Configure Environment (.env)

Copy `.env.example` to `.env`:

```bash
copy .env.example .env
```

Open `.env` and configure your API keys:
```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your_supabase_anon_key
DEFAULT_VOICE=nova
```

*(Note: If you leave `.env` empty, the system automatically uses smart local fallbacks and local memory storage so you can test all UI flows instantly!)*

### 3. Run the Application

**On Windows:**
Double-click `run.bat` or run:
```bash
python run.py
```

**Or with Uvicorn directly:**
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Open your browser at:
👉 **`http://localhost:8000`**

Interactive API Docs:
👉 **`http://localhost:8000/docs`**

---

## 🗄️ Supabase Database Setup

1. Log in to [Supabase](https://supabase.com) and create a new project.
2. Go to the **SQL Editor** tab in your Supabase dashboard.
3. Open `database/schema.sql` from this project, paste the SQL code into Supabase, and click **Run**.
4. Copy your **Project URL** and **Anon API Key** from Project Settings -> API into your `.env` file.

---

## 💻 Running & Debugging in VS Code

1. Open the `ai-voice-agent` folder in VS Code (`code .`).
2. Press `F5` or go to the **Run & Debug** panel and select **"FastAPI: Aura Voice Agent"**.
3. Set breakpoints in any router (`voice.py`, `chat.py`, `llm_service.py`) and test interactions in real-time.
