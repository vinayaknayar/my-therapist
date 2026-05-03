import os
from dotenv import load_dotenv

load_dotenv()

_groq_client = None
_gemini_client = None

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GROQ_API_KEY:
    from groq import Groq
    _groq_client = Groq(api_key=GROQ_API_KEY)

if GEMINI_API_KEY:
    from google import genai
    _gemini_client = genai.Client(api_key=GEMINI_API_KEY)


def _call_groq(messages: list[dict]) -> str:
    response = _groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=1024,
    )
    return response.choices[0].message.content.strip()


def _call_gemini(messages: list[dict]) -> str:
    prompt = "\n".join([m["content"] for m in messages])
    response = _gemini_client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt
    )
    return response.text.strip()


def call_llm(messages: list[dict]) -> str:
    # Try Groq first, fall back to Gemini on any error
    if _groq_client:
        try:
            return _call_groq(messages)
        except Exception as e:
            print(f"[LLM] Groq failed ({e}), falling back to Gemini")

    if _gemini_client:
        return _call_gemini(messages)

    raise RuntimeError("No LLM client available. Set GROQ_API_KEY or GEMINI_API_KEY in .env")
