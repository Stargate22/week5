
"""Jungle Chat web application."""

import json
import os
import re
from pathlib import Path

import requests
from flask import Flask, Response, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

import db

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    "You are a friendly assistant. Give short and clear answers in English.",
)

HISTORY_LIMIT = int(os.environ.get("HISTORY_LIMIT", "10"))
MAX_MESSAGE_LEN = 2000
SESSION_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")

app = Flask(__name__)

# Support the /viikko5/ path behind Nginx.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_prefix=1)

# Read the deployed version when the application starts.
revision_file = Path(__file__).with_name("REVISION")
REVISION = (
    revision_file.read_text(encoding="utf-8").strip()
    if revision_file.is_file()
    else "local"
)


def _ndjson(data):
    return json.dumps(data, ensure_ascii=False) + "\n"


@app.get("/")
def index():
    return render_template("index.html", model=OLLAMA_MODEL)

@app.get("/documentation")
def documentation():
    return render_template("documentation.html")


@app.get("/health")
def health():
    return REVISION + "\n"


@app.get("/api/history/<session_id>")
def history(session_id):
    if not SESSION_RE.fullmatch(session_id):
        return jsonify(error="Invalid session ID"), 400

    try:
        return jsonify(db.get_history(session_id, limit=50))
    except db.DatabaseError:
        app.logger.error("Could not load conversation history")
        return jsonify(error="Database error"), 503


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return jsonify(error="Invalid request"), 400

    session_id = str(data.get("session_id", "")).strip()
    message = str(data.get("message", "")).strip()

    if not SESSION_RE.fullmatch(session_id):
        return jsonify(error="Invalid session ID"), 400

    if not message:
        return jsonify(error="Message is empty"), 400

    if len(message) > MAX_MESSAGE_LEN:
        return jsonify(error="Message is too long"), 400

    try:
        past = db.get_history(session_id, limit=HISTORY_LIMIT)
        db.save_message(session_id, "user", message)
    except db.DatabaseError:
        app.logger.error("Could not save message")
        return jsonify(error="Database error"), 503

    messages = (
        [{"role": "system", "content": SYSTEM_PROMPT}]
        + past
        + [{"role": "user", "content": message}]
    )

    def generate():
        parts = []

        try:
            with requests.post(
                f"{OLLAMA_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": messages,
                    "stream": True,
                },
                stream=True,
                timeout=(5, 300),
            ) as response:
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line:
                        continue

                    chunk = json.loads(line)
                    token = chunk.get("message", {}).get("content", "")

                    if token:
                        parts.append(token)
                        yield _ndjson({"token": token})

                    if chunk.get("done"):
                        break

        except (requests.RequestException, ValueError):
            app.logger.error("Ollama request failed")
            yield _ndjson({"error": "The model did not respond. Please try again."})
            return

        reply = "".join(parts)

        if reply:
            try:
                db.save_message(session_id, "assistant", reply)
            except db.DatabaseError:
                app.logger.error("Could not save the reply")
                yield _ndjson({"error": "Could not save the reply"})
                return

        yield _ndjson({"done": True})

    return Response(
        generate(),
        mimetype="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
