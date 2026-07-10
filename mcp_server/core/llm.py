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
    from google.genai import types
    system_parts = [m["content"] for m in messages if m["role"] == "system"]
    system_instruction = "\n\n".join(system_parts) if system_parts else None
    history = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "model" if m["role"] == "assistant" else "user"
        history.append(types.Content(role=role, parts=[types.Part(text=m["content"])]))
    last = history.pop() if history else types.Content(role="user", parts=[types.Part(text="")])
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        max_output_tokens=1024,
    )
    chat = _gemini_client.chats.create(model="gemini-2.5-flash", history=history, config=config)
    response = chat.send_message(last.parts[0].text)
    return response.text.strip()


def call_llm(messages: list[dict]) -> str:
    # Gemini primary, Groq fallback
    if _gemini_client:
        try:
            return _call_gemini(messages)
        except Exception as e:
            print(f"[LLM] Gemini failed ({e}), falling back to Groq")

    if _groq_client:
        return _call_groq(messages)

    raise RuntimeError("No LLM client available. Set GROQ_API_KEY or GEMINI_API_KEY in .env")
