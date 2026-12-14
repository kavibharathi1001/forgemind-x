import os
import time
import json
import re
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

PRIMARY_MODEL = os.getenv("GROQ_MODEL_PRIMARY", "llama-3.3-70b-versatile")
FAST_MODEL = os.getenv("GROQ_MODEL_FAST", "llama-3.1-8b-instant")

_client: Optional[Groq] = None


def get_groq_client() -> Groq:
    """Return a lazily initialized Groq client."""
    global _client
    if _client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your environment or backend/.env file."
            )
        _client = Groq(api_key=api_key)
    return _client


def call_groq(
    messages: List[Dict[str, str]],
    *,
    model: Optional[str] = None,
    temperature: float = 0.5,
    max_tokens: int = 800,
    json_mode: bool = False,
    retries: int = 2,
) -> str:
    """
    Call Groq chat completions with retry/backoff and automatic fast-model fallback
    on rate limits or transient errors.
    """
    client = get_groq_client()
    target_model = model or PRIMARY_MODEL
    kwargs: Dict[str, Any] = {
        "model": target_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            response = client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except Exception as exc:
            last_error = exc
            # On final retry, fall back to FAST_MODEL if we were using PRIMARY_MODEL
            if attempt == retries - 1 and kwargs["model"] != FAST_MODEL:
                kwargs["model"] = FAST_MODEL
            if attempt < retries:
                time.sleep(0.8 * (2 ** attempt))

    raise RuntimeError(f"Groq API call failed after {retries + 1} attempts: {last_error}")


def parse_json_response(text: str, fallback: Dict[str, Any]) -> Dict[str, Any]:
    """Safely parse JSON from an LLM response, stripping markdown fences if present."""
    if not text:
        return fallback
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return fallback
