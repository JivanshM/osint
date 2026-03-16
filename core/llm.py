"""
LLM Client — Abstraction over OpenRouter / AIML API.
Uses OpenAI-compatible SDK pointed at the configured base URL.
Includes retry logic and explicit auth handling.
"""
import time
import httpx
import structlog
from openai import OpenAI
from config.settings import settings

logger = structlog.get_logger()

# Reusable client singleton (avoids re-creating on every call)
_client: OpenAI | None = None


def get_llm_client() -> OpenAI:
    """Returns an OpenAI-compatible client pointed at the configured API."""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            default_headers={
                "Authorization": f"Bearer {settings.llm_api_key}",
            },
            timeout=httpx.Timeout(120.0, connect=15.0),
        )
    return _client


def _call_with_retry(fn, max_retries: int = 3, base_delay: float = 2.0):
    """Call fn() with exponential backoff retries on transient errors."""
    last_err = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            last_err = e
            err_str = str(e)
            # Retry on 401 (auth glitch), 429 (rate limit), 5xx (server errors)
            retryable = any(code in err_str for code in ["401", "429", "500", "502", "503", "504"])
            if not retryable or attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            logger.warning(
                "LLM call failed, retrying",
                attempt=attempt + 1,
                delay=delay,
                error=err_str[:200],
            )
            time.sleep(delay)
    raise last_err


def chat_completion(
    prompt: str,
    system: str = "You are an expert OSINT intelligence analyst.",
    model: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
) -> str:
    """Simple chat completion wrapper with retry logic."""
    client = get_llm_client()
    use_model = model or settings.llm_model

    def _call():
        response = client.chat.completions.create(
            model=use_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    logger.info("LLM call", model=use_model, prompt_len=len(prompt))
    result = _call_with_retry(_call)
    logger.info("LLM response", model=use_model, response_len=len(result))
    return result


def chat_completion_json(
    prompt: str,
    system: str = "You are an expert OSINT intelligence analyst. Always respond with valid JSON.",
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> str:
    """Chat completion that instructs the model to return JSON, with retry logic."""
    client = get_llm_client()
    use_model = model or settings.llm_model

    def _call():
        response = client.chat.completions.create(
            model=use_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or "{}"

    logger.info("LLM JSON call", model=use_model, prompt_len=len(prompt))
    result = _call_with_retry(_call)
    logger.info("LLM JSON response", model=use_model, response_len=len(result))
    return result
