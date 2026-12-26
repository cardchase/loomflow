"""Calls to Google's Gemini models, shared by the tools that use them and the chat panel."""
import os
from typing import Any, List, Optional

from app.tools.base import ConfigurationError

# "latest" follows Google's current Flash model, so the tool keeps working when a version is retired.
DEFAULT_MODEL = "gemini-flash-latest"
MODELS = [{"label": "Gemini Flash (newest)", "value": DEFAULT_MODEL}, {"label": "Gemini 3.5 Flash", "value": "gemini-3.5-flash"},
          {"label": "Gemini 3.1 Flash-Lite (cheapest)", "value": "gemini-3.1-flash-lite"}]


def api_key(typed: str = "") -> str:
    return typed or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""


def client(typed: str = "") -> Any:
    key = api_key(typed)
    if not key:
        raise ConfigurationError("Enter a Gemini API key, or set the GEMINI_API_KEY environment variable. Keys are free at aistudio.google.com.")
    from google import genai
    from google.genai import types
    return genai.Client(api_key=key, http_options=types.HttpOptions(
        timeout=120_000, retry_options=types.HttpRetryOptions(attempts=4, http_status_codes=[429, 500, 502, 503, 504])))


def generate(conn: Any, model: str, prompt: str, file: Optional[str] = None, search: bool = False) -> str:
    contents: List[Any] = [prompt]
    config = {"tools": [{"google_search": {}}]} if search else None
    uploaded = conn.files.upload(file=file) if file else None
    try:
        if uploaded is not None:
            contents.append(uploaded)
        reply = conn.models.generate_content(model=model or DEFAULT_MODEL, contents=contents, config=config)
        if not reply.text:
            raise RuntimeError("Gemini returned no text. Its safety filter may have blocked the request.")
        return reply.text.strip()
    finally:
        if uploaded is not None:
            conn.files.delete(name=uploaded.name)
