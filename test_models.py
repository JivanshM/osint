"""Test which models work on AIML API."""
from openai import OpenAI
from config.settings import settings

client = OpenAI(
    api_key=settings.llm_api_key,
    base_url=settings.llm_base_url,
    default_headers={"Authorization": f"Bearer {settings.llm_api_key}"},
)

models = ["gpt-4o-mini", "gpt-4o", "o3-mini", "google/gemini-2.0-flash", "mistralai/mistral-small-latest"]

for m in models:
    try:
        resp = client.chat.completions.create(
            model=m,
            messages=[{"role": "user", "content": "Say hello in one word"}],
            max_tokens=50,
            temperature=0.1,
        )
        content = resp.choices[0].message.content or ""
        print(f"OK    {m}: {content[:50]}")
    except Exception as e:
        print(f"FAIL  {m}: {str(e)[:120]}")
