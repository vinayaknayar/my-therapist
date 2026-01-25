from mcp_server.prompts.system import SYSTEM_PROMPT
from mcp_server.prompts.tools import TOOLS_PROMPT
from mcp_server.db.memory import get_recent_messages
from mcp_server.core.intent import Intent

MAX_MEMORY_MESSAGES = 10

INTENT_PROMPTS = {
    Intent.STRESS: "User is feeling stressed or anxious. Respond calmly and grounding.",
    Intent.SADNESS: "User feels sad or low. Be empathetic and validating.",
    Intent.CRISIS: (
        "User may be at risk of self-harm. "
        "Respond with care, encourage professional help, "
        "and avoid giving advice."
    ),
    Intent.GENERAL: ""
}

def build_prompt(user_id: int, user_message: str, intent: Intent) -> list[dict]:
    messages = []
    # System identity
    messages.append({
        "role": "system",
        "content": SYSTEM_PROMPT
    })
    # Tool awareness
    messages.append({
        "role": "system",
        "content": TOOLS_PROMPT
    })
    # Intent injection (hidden guidance)
    intent_hint = INTENT_PROMPTS.get(intent)
    if intent_hint:
        messages.append({
            "role": "system",
            "content": intent_hint
        })
    # Conversation memory
    history = get_recent_messages(user_id, limit=MAX_MEMORY_MESSAGES)
    for msg in history:
        messages.append({
            "role": msg.role,
            "content": msg.content
        })
    # Current message
    messages.append({
        "role": "user",
        "content": user_message
    })
    return messages