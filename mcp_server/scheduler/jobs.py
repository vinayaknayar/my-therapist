from datetime import datetime
from mcp_server.database import SessionLocal
from mcp_server.models import Reminder
from bot.notify import notify_user_via_telegram

def process_reminders():
    now = datetime.utcnow()
    print(f"[DEBUG] process_reminders called at {now}")
    db = SessionLocal()
    reminders = db.query(Reminder).filter(
        Reminder.run_at <= now,
        Reminder.delivered == False
    ).all()
    print(f"[DEBUG] Found {len(reminders)} due reminders")
    for reminder in reminders:
        print(f"[DEBUG] Processing reminder: user_id={reminder.user_id}, message='{reminder.message}', run_at={reminder.run_at}")
        # Send reminder to Telegram user
        try:
            notify_user_via_telegram(reminder.user_id, f"⏰ Reminder: {reminder.message}")
        except Exception as e:
            print(f"Failed to send Telegram reminder: {e}")
        reminder.delivered = True
        db.add(reminder)
    db.commit()
    db.close()
