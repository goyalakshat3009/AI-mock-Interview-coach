"""All Groq calls live here, so later steps reuse one place."""
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

ENV_FILE = Path(__file__).with_name(".env")
DEFAULT_MODEL = "openai/gpt-oss-120b"


def load_settings():
    """Read the key and model from .env. utf-8-sig copes with Notepad's BOM."""
    load_dotenv(ENV_FILE, override=True, encoding="utf-8-sig")
    key = os.getenv("GROQ_API_KEY", "").strip()
    if key == "paste_your_key_here":
        key = ""
    model = os.getenv("GROQ_MODEL", "").strip() or DEFAULT_MODEL
    return key, model


def ask(messages, temperature=0.5, max_tokens=2048, json_mode=False):
    """Send a chat to Groq and return the reply text."""
    key, model = load_settings()
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to the .env file.")
    extra = {}
    if model.startswith("openai/gpt-oss"):
        extra["reasoning_effort"] = "low"  # faster, saves free-tier tokens
    if json_mode:
        extra["response_format"] = {"type": "json_object"}
    reply = Groq(api_key=key).chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_completion_tokens=max_tokens,
        **extra,
    )
    return reply.choices[0].message.content or ""
