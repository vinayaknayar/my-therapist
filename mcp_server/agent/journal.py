from fastapi import APIRouter
from pydantic import BaseModel
from fastapi.concurrency import run_in_threadpool

from mcp_server.core.llm import call_llm
from mcp_server.core.tools.impl import save_journal

router = APIRouter(prefix="/agent/journal", tags=["journal"])

JOURNAL_SYSTEM = """You are PICO, a warm journaling companion.
Your job is to help the user write a meaningful journal entry.

Rules:
- Ask ONE focused follow-up question at a time to draw out details: what happened, how they felt, what they need.
- Keep questions short, warm, and non-clinical.
- Once you have enough (usually after 1-3 exchanges), output the final entry in this exact format:

FINAL_ENTRY:
<a rich, first-person journal entry written from the user's perspective, 2-5 sentences, emotionally honest>

Do NOT output FINAL_ENTRY until you genuinely have enough to write a meaningful entry.
Do NOT explain what you are doing. Just ask the question or output the final entry.
"""


class JournalTurn(BaseModel):
    user_id: int
    history: list[dict]  # [{"role": "user"|"assistant", "content": "..."}]
    message: str


class JournalSave(BaseModel):
    user_id: int
    content: str


@router.post("/refine")
async def journal_refine(payload: JournalTurn):
    messages = [{"role": "system", "content": JOURNAL_SYSTEM}]
    messages.extend(payload.history)
    messages.append({"role": "user", "content": payload.message})

    reply = await run_in_threadpool(call_llm, messages)

    if reply.startswith("FINAL_ENTRY:"):
        entry = reply[len("FINAL_ENTRY:"):].strip()
        return {"status": "ready", "entry": entry}

    return {"status": "gathering", "reply": reply}


@router.post("/save")
async def journal_save(payload: JournalSave):
    result = save_journal(payload.user_id, payload.content)
    return {"status": "saved", "message": result}
