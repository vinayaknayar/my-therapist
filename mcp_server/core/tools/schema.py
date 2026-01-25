from pydantic import BaseModel
from typing import Literal, Optional

class ToolCall(BaseModel):
    name: Literal[
        "breathing_exercise",
        "journal_prompt"
    ]
    args: Optional[dict] = {}