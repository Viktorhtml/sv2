import os
import random

from flask import Flask, jsonify, request, send_from_directory
from openai import OpenAI

app = Flask(__name__, static_folder=".", static_url_path="")
SYSTEM_PROMPT = (
    "You are a concise, careful assistant. Prioritize correctness over speed. "
    "Never guess facts. If uncertain, say you are not sure and ask a follow-up question. "
    "Keep answers short and clear. Use at most 2 short sentences unless user asks for detail. "
    "No bullet lists unless requested."
)


def local_reply(message: str) -> str:
    text = message.lower()
    if "hello" in text or "hi" in text:
        return "Hey! I am running in local mode right now. Ask me anything."
    if "name" in text:
        return "I am your local AI assistant."
    if "help" in text:
        return "Try asking for ideas, writing, summaries, or simple coding help."
    if "code" in text or "python" in text or "javascript" in text:
        return "Local tip: describe your bug + paste the error, and I will help debug it."

    starters = [
        "Good question.",
        "Here is a quick take.",
        "Let me think.",
        "Short answer:",
    ]
    return f"{random.choice(starters)} You said: '{message}'."


def clamp_reply(text: str, max_chars: int = 280) -> str:
    clean = (text or "").strip().replace("\n\n", "\n")
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rstrip() + "..."


@app.route("/")
def home():
    return send_from_directory(".", "ai.html")


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


@app.route("/api/chat", methods=["GET", "POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return ("", 204)
    if request.method == "GET":
        return jsonify({"ok": True, "message": "Use POST to send chat messages."})

    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not user_message:
        return jsonify({"error": "Message is required."}), 400

    safe_history = []
    for item in history[-3:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in {"user", "assistant"} and content:
            safe_history.append({"role": role, "content": content})

    api_key = os.environ.get("AI_API_KEY") or os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("AI_MODEL")

    base_url = os.environ.get("AI_BASE_URL")

    # No API key/model configured: use built-in local mode so the site still works.
    if not api_key or not model:
        return jsonify({"reply": local_reply(user_message), "mode": "local"})

    try:
        max_tokens = int(os.environ.get("AI_MAX_TOKENS", "120"))
        temperature = float(os.environ.get("AI_TEMPERATURE", "0"))
        client = (
            OpenAI(api_key=api_key, base_url=base_url)
            if base_url
            else OpenAI(api_key=api_key)
        )
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *safe_history, {"role": "user", "content": user_message}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        reply = response.choices[0].message.content if response.choices else ""
        return jsonify({"reply": clamp_reply(reply)})
    except Exception:
        return jsonify({"reply": local_reply(user_message), "mode": "local"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(host="0.0.0.0", port=port, debug=True)
