import httpx
from .config import TELEGRAM_BOT_TOKEN


async def notify_user_via_telegram(user_id: int, text: str):
    print(f"[DEBUG] Sending Telegram reminder to user_id={user_id} with text='{text}'")
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set in config.")

    telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            telegram_url, json={"chat_id": user_id, "text": text}
        )

    print(f"[DEBUG] Telegram API response: {resp.status_code} {resp.text}")
    resp.raise_for_status()
