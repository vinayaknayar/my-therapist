from datetime import datetime, timedelta
from mcp_server.database import SessionLocal
from mcp_server.models import Reminder
from bot.notify import notify_user_via_telegram


async def process_reminders(_context=None):
    now = datetime.utcnow()
    print(f"[DEBUG] process_reminders called at {now}")
    db = SessionLocal()
    try:
        # Deliver due reminders
        due = (
            db.query(Reminder)
            .filter(Reminder.run_at <= now, Reminder.delivered == False)
            .all()
        )
        print(f"[DEBUG] Found {len(due)} due reminders")
        for reminder in due:
            print(
                f"[DEBUG] Processing reminder: user_id={reminder.user_id}, message='{reminder.message}', run_at={reminder.run_at}"
            )
            await notify_user_via_telegram(
                reminder.user_id, f"⏰ Reminder: {reminder.message}"
            )
            reminder.delivered = True

        # Delete delivered reminders older than 1 month
        cutoff = now - timedelta(days=30)
        old = (
            db.query(Reminder)
            .filter(Reminder.delivered == True, Reminder.run_at <= cutoff)
            .all()
        )
        for reminder in old:
            db.delete(reminder)
        if old:
            print(f"[DEBUG] Deleted {len(old)} old delivered reminders")

        db.commit()
    finally:
        db.close()
