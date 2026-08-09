from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")


def _gemini_complete(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError("google-genai is not installed") from exc

    client = genai.Client(api_key=api_key)
    configured = os.getenv("GEMINI_MODEL", "").strip()
    candidates = [
        model
        for model in [
            configured,
            "gemini-2.0-flash",
            "gemini-2.0-flash-001",
            "gemini-1.5-flash",
            "gemini-1.5-flash-latest",
            "gemini-flash-latest",
        ]
        if model
    ]
    # Preserve order while removing duplicates.
    models: list[str] = []
    for model in candidates:
        if model not in models:
            models.append(model)

    errors: list[str] = []
    for model in models:
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            text = getattr(response, "text", None)
            if text:
                return text.strip()
            errors.append(f"{model}: empty response")
        except Exception as exc:  # noqa: BLE001 - try next Gemini model
            errors.append(f"{model}: {exc}")

    raise RuntimeError("Gemini failed for all models: " + " | ".join(errors))


def _groq_complete(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("XAI_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("openai is not installed") from exc

    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    text = response.choices[0].message.content if response.choices else None
    if not text:
        raise RuntimeError("Groq returned an empty response")
    return text.strip()


PROVIDERS = {
    "gemini": _gemini_complete,
    "groq": _groq_complete,
}


def complete(prompt: str) -> tuple[str, str, list[str]]:
    """Return (text, provider_name, prior_provider_errors). Tries primary then fallback."""
    primary = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    fallback = os.getenv("LLM_FALLBACK_PROVIDER", "groq").strip().lower()
    order = [primary]
    if fallback and fallback != primary:
        order.append(fallback)

    errors: list[str] = []
    for name in order:
        handler = PROVIDERS.get(name)
        if handler is None:
            errors.append(f"{name}: unknown provider")
            continue
        try:
            return handler(prompt), name, list(errors)
        except Exception as exc:  # noqa: BLE001 - intentional provider fallback
            errors.append(f"{name}: {exc}")

    raise RuntimeError("All LLM providers failed: " + " | ".join(errors))
