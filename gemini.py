"""A very small client for the Gemini API, using only the Python standard library."""

import base64
import json
import os
import time
import urllib.error
import urllib.request

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"

LISTEN_MODEL = "gemini-3.5-flash-lite"   # cheap and quick: hears the student, rates the turn
TALK_MODEL = "gemini-3.5-flash-lite"     # plays Margaret and writes the feedback
# Turn text into speech. The free tier allows only a few requests a minute for each model, so the
# second is used when the first is busy. After that the browser's own voice takes over.
VOICE_MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")

# US dollars per 1 million tokens (input, output), paid tier, from 1 January 2027.
# Source: https://ai.google.dev/gemini-api/docs/pricing, checked 25 December 2026.
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.8-flash": (1.50, 7.50),
    "gemini-3.8-flash-tts": (1.00, 18.00),
    "gemini-3.8-flash-lite-tts": (1.00, 12.00),
}


class GeminiError(Exception):
    """Carries a message that is safe to show to the student."""


def load_key():
    """Read GEMINI_API_KEY from the environment, or from .env beside this file."""
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                name, _, value = line.partition("=")
                if name.strip() == "GEMINI_API_KEY":
                    return value.strip().strip("\"'")
    return ""


def _post(body, timeout=12, tries=3):
    key = load_key()
    if not key:
        raise GeminiError("There is no API key yet. Add GEMINI_API_KEY to the .env file.")
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            print("Gemini error", error.code, error.read().decode(errors="replace")[:500])
            if error.code == 429:
                raise GeminiError("The free AI quota is used up for now. Wait a minute and try again.")
            if error.code >= 500 and attempt == tries:
                raise GeminiError("The AI service is very busy. Please try that again.")
            if error.code < 500:
                raise GeminiError("The AI service refused the request. Details are in the terminal.")
        except OSError as error:
            print("Network error", error)
            if attempt == tries:
                raise GeminiError("The AI service did not answer in time. Please try that again.")
        time.sleep(1)


def _output(result, kind):
    """Collect the content blocks of one kind ("text" or "audio") from the model's output."""
    return [
        block
        for step in result.get("steps", []) if step.get("type") == "model_output"
        for block in step.get("content", []) if block.get("type") == kind
    ]


def _count(result, model, usage):
    """Add this call's tokens to the session's running total."""
    used = result.get("usage", {})
    total = usage.setdefault(model, [0, 0])
    total[0] += used.get("total_input_tokens", 0)
    total[1] += used.get("total_output_tokens", 0) + used.get("total_thought_tokens", 0)


def generate(model, system, text, usage, audio=None, schema=None, thinking="low"):
    """Ask for text, or for JSON if a schema is given. audio is (bytes, mime type)."""
    content = [{"type": "text", "text": text}]
    if audio:
        data, mime = audio
        content.append({"type": "audio", "mime_type": mime,
                        "data": base64.b64encode(data).decode()})
    body = {
        "model": model,
        "store": False,  # do not keep the conversation on Google's side for later retrieval
        "system_instruction": system,
        "input": [{"type": "user_input", "content": content}],
        "generation_config": {"thinking_level": thinking},
    }
    if schema:
        body["response_format"] = {"type": "text", "mime_type": "application/json", "schema": schema}

    result = _post(body)
    _count(result, model, usage)
    answer = "".join(block.get("text", "") for block in _output(result, "text")).strip()
    if not schema:
        if not answer:
            raise GeminiError("The AI gave an empty answer. Please try again.")
        return answer
    try:
        return json.loads(answer)
    except ValueError:
        raise GeminiError("The AI gave an answer the app could not read. Please try again.")


def speak(text, voice, style, usage):
    """Return the text as WAV audio, trying each voice model once."""
    for model in VOICE_MODELS:
        try:
            result = _post({
                "model": model,
                "store": False,
                "input": [{"type": "user_input", "content": [{
                    "type": "text", "text": text,
                    "annotations": [{"type": "speech_metadata", "style": style}],
                }]}],
                "response_format": {"type": "audio"},
                "generation_config": {"speech_config": [{"voice": voice}]},
            }, timeout=12, tries=1)
        except GeminiError:
            continue
        _count(result, model, usage)
        blocks = _output(result, "audio")
        if blocks:
            return base64.b64decode(blocks[0]["data"])
    raise GeminiError("The AI voice is not available right now.")


def cost(usage):
    """Paid-tier cost in US dollars of the tokens counted so far."""
    return sum((used[0] * PRICES[model][0] + used[1] * PRICES[model][1]) / 1_000_000
               for model, used in usage.items())
