"""
AI Voice Agent - Cross-Platform Application Launcher
"""
import os
import sys
import socket
import subprocess
import webbrowser
import time
from pathlib import Path

# Force UTF-8 encoding on standard output for Windows CMD / PowerShell
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent

def check_dependencies():
    print("[*] Checking Python dependencies...")
    try:
        import fastapi
        import uvicorn
        import pydantic
        import multipart
        print("[+] Core web framework dependencies found.")
    except ImportError as e:
        print(f"[!] Installing missing dependencies ({e})...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")])
        print("[+] Dependencies installed successfully.")

def find_available_port(start_port=8000):
    """Find a free port starting from start_port."""
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            # If connect_ex returns non-zero, the port is free to bind
            if s.connect_ex(('127.0.0.1', port)) != 0:
                return port
    return start_port

def start_server():
    # Add root directory to sys.path so backend.app is cleanly imported
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))
    os.environ["PYTHONPATH"] = str(BASE_DIR)
    
    port = find_available_port(8000)
    app_url = f"http://127.0.0.1:{port}"
    docs_url = f"http://127.0.0.1:{port}/docs"

    print("\n=======================================================")
    print("      [AURA AI] VOICE AGENT SERVER STARTING           ")
    print("=======================================================")
    print(f"[*] Base Directory: {BASE_DIR}")
    print(f"[*] Access URL:     {app_url}")
    print(f"[*] API Docs:       {docs_url}")
    print("=======================================================\n")

    # Open browser automatically after server is ready
    def open_browser():
        time.sleep(1.5)
        webbrowser.open(app_url)

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    try:
        import uvicorn
        uvicorn.run(
            "backend.app.main:app",
            host="127.0.0.1",
            port=port,
            reload=False
        )
    except KeyboardInterrupt:
        print("\n[*] Server shutdown gracefully.")

if __name__ == "__main__":
    check_dependencies()
    start_server()
