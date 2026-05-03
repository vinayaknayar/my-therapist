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


async def notify_user_with_reminder(user_id: int, message: str):
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set in config.")

    telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": user_id,
        "text": f"⏰ Reminder: {message}",
        "reply_markup": {
            "inline_keyboard": [[
                {"text": "✅ Done", "callback_data": "reminder_done"},
                {"text": "⏰ Snooze 10 min", "callback_data": "reminder_snooze"},
            ]]
        }
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(telegram_url, json=payload)
    resp.raise_for_status()


async def notify_user_with_checkin(user_id: int):
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set in config.")

    telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": user_id,
        "text": "📓 Hey, the day is almost over — did you want to write anything in your journal before it ends?",
        "reply_markup": {
            "inline_keyboard": [[
                {"text": "✅ Yes, let's journal", "callback_data": "checkin_yes"},
                {"text": "❌ No, I'm good", "callback_data": "checkin_no"},
            ]]
        }
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(telegram_url, json=payload)
    resp.raise_for_status()
