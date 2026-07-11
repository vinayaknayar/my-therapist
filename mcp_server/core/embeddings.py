import os
from dotenv import load_dotenv

load_dotenv()

_gemini_client = None

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    from google import genai
    _gemini_client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options={"api_version": "v1"},
    )


def embed_text(text: str) -> list[float] | None:
    if not _gemini_client:
        return None
    result = _gemini_client.models.embed_content(
        model="text-embedding-004",
        contents=text,
    )
    return result.embeddings[0].values
