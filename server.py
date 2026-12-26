"""Run with: python3 server.py, then open http://localhost:8000"""

import json
import os
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import gemini
from margaret import OPENING, Session

PORT = int(os.environ.get("PORT", 8000))
MAX_AUDIO = 5 * 1024 * 1024
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/wav"}
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}

sessions = {}


def forget_old_sessions():
    for key, session in list(sessions.items()):
        if time.time() - session.touched > 3600:
            sessions.pop(key, None)


def print_cost(session):
    """Shows real token use in the terminal, for the cost-per-session figure."""
    print(f"\nSession: {len(session.noticed)} student turns, about US${gemini.cost(session.usage):.4f} at paid prices")
    for model, (tokens_in, tokens_out) in session.usage.items():
        print(f"  {model}: {tokens_in} tokens in, {tokens_out} out")


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind="application/json"):
        if kind == "application/json":
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path not in FILES:
            return self.send(404, {"error": "Not found"})
        name, kind = FILES[self.path]
        with open(os.path.join(STATIC, name), "rb") as f:
            self.send(200, f.read(), kind)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_AUDIO:
            self.close_connection = True
            return self.send(413, {"error": "That recording is too long."})
        body = self.rfile.read(length)

        if self.path == "/api/start":
            forget_old_sessions()
            key = secrets.token_urlsafe(16)
            sessions[key] = Session()
            return self.send(200, {"session": key, "text": OPENING})

        key = self.headers.get("X-Session", "")
        session = sessions.get(key)
        if not session:
            return self.send(404, {"error": "This session has ended. Please start again."})
        session.touched = time.time()
        try:
            with session.lock:
                self.handle_session(key, session, body)
        except gemini.GeminiError as error:
            self.send(502, {"error": str(error)})

    def handle_session(self, key, session, body):
        if self.path == "/api/turn":
            mime = self.headers.get("Content-Type", "").split(";")[0]
            if mime not in AUDIO_TYPES or not body:
                return self.send(400, {"error": "No usable recording arrived."})
            self.send(200, session.turn(body, mime))
        elif self.path == "/api/speech":
            self.send(200, gemini.speak(*session.to_speak, session.usage), "audio/wav")
        elif self.path == "/api/stop":
            self.send(200, session.stop())
        elif self.path == "/api/resume":
            session.resume()
            self.send(200, {})
        elif self.path == "/api/feedback":
            result = session.feedback()
            print_cost(session)
            sessions.pop(key, None)  # nothing is kept after the feedback
            self.send(200, result)
        else:
            self.send(404, {"error": "Not found"})

    def log_message(self, *args):
        pass  # keep the terminal quiet, and keep conversations out of it


if __name__ == "__main__":
    if not gemini.load_key():
        print("No GEMINI_API_KEY found. Copy .env.example to .env and add your key.")
    print(f"Open http://localhost:{PORT} (Ctrl+C to stop)")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
