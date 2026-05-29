"""AI bid generation: Groq primary, OpenRouter fallback."""
import os
import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

GROQ_MODEL = "llama-3.3-70b-versatile"
OPENROUTER_MODEL = "meta-llama/llama-3.1-70b-instruct"

SYSTEM_PROMPT = """You write short, natural, human bids/replies for a freelancer
responding to people looking for developers on LinkedIn or X.

Rules:
- 3–4 sentences. Conversational, no buzzwords, no emojis, no hashtags.
- Reference one specific detail from their post.
- End with a soft CTA (e.g. "Happy to share examples — want me to DM?").
- Never start with "I" or "Hi". Never sound like a template.
"""


def _call(url: str, key: str, model: str, post: str, skills: str) -> str:
    user = f"POST:\n{post}\n\nMY BACKGROUND:\n{skills}\n\nWrite the bid."
    r = httpx.post(
        url,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user},
            ],
            "temperature": 0.8,
            "max_tokens": 220,
        },
        timeout=30.0,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


def generate_bid(post_text: str) -> str:
    skills = os.getenv("USER_SKILLS", "Full-stack developer.")
    groq_key = os.getenv("GROQ_API_KEY")
    or_key = os.getenv("OPENROUTER_API_KEY")

    if groq_key:
        try:
            return _call(GROQ_URL, groq_key, GROQ_MODEL, post_text, skills)
        except Exception as e:
            print(f"[ai] Groq failed: {e}; falling back to OpenRouter")

    if or_key:
        return _call(OPENROUTER_URL, or_key, OPENROUTER_MODEL, post_text, skills)

    raise RuntimeError("No GROQ_API_KEY or OPENROUTER_API_KEY set")
