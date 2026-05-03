import httpx
from .config import MCP_SERVER_URL


async def send_message_to_mcp(user_id: int, message: str, timezone: str = "UTC", current_datetime: str = None):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/agent/message",
            json={"user_id": user_id, "message": message, "timezone": timezone, "current_datetime": current_datetime},
            timeout=30
        )
        response.raise_for_status()
        return response.json()


async def journal_refine(user_id: int, history: list, message: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/agent/journal/refine",
            json={"user_id": user_id, "history": history, "message": message},
            timeout=30
        )
        response.raise_for_status()
        return response.json()


async def get_user_timezone(user_id: int) -> str:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{MCP_SERVER_URL}/user/timezone/{user_id}",
                timeout=10
            )
            response.raise_for_status()
            return response.json().get("timezone", "UTC")
    except Exception:
        return "UTC"


async def set_user_timezone(user_id: int, timezone: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/user/timezone",
            json={"user_id": user_id, "timezone": timezone},
            timeout=10
        )
        response.raise_for_status()


async def journal_save(user_id: int, content: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{MCP_SERVER_URL}/agent/journal/save",
            json={"user_id": user_id, "content": content},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
