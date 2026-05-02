from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from mcp_server.database import SessionLocal
from mcp_server.models import Reminder, JournalEntry


def _to_local(dt: datetime, tz_name: str) -> str:
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("UTC")
    local = dt.replace(tzinfo=dt_timezone.utc).astimezone(tz)
    return local.strftime("%Y-%m-%d %H:%M %Z")


def breathing_exercise():
    return (
        "Let’s slow things down.\n\n"
        "• Inhale for 4 seconds\n"
        "• Hold for 4 seconds\n"
        "• Exhale for 6 seconds\n\n"
        "Repeat this 5 times."
    )


def journal_prompt():
    return (
        "Take a moment to write about:\n"
        "• What are you feeling right now?\n"
        "• What triggered it?\n"
        "• What do you need most in this moment?"
    )


# --- Reminder Tool ---
def create_reminder(user_id: int, message: str, minutes: int):
    run_at = datetime.utcnow() + timedelta(minutes=minutes)
    print(
        f"[DEBUG] Creating reminder for user_id={user_id}, message='{message}', run_at={run_at}"
    )
    db = SessionLocal()
    reminder = Reminder(
        user_id=user_id,
        message=message,
        run_at=run_at
    )
    db.add(reminder)
    db.commit()
    db.close()
    return f"⏰ Reminder set for {minutes} minutes from now."


def list_reminders(user_id: int, timezone: str = "UTC"):
    db = SessionLocal()
    reminders = (
        db.query(Reminder)
        .filter(Reminder.user_id == user_id, Reminder.delivered == False)
        .order_by(Reminder.run_at.asc())
        .all()
    )
    db.close()
    if not reminders:
        return "You have no upcoming reminders."
    lines = ["Your upcoming reminders:"]
    for r in reminders:
        lines.append(f"- '{r.message}' at {_to_local(r.run_at, timezone)}")
    return "\n".join(lines)


def cancel_reminder(user_id: int, message: str):
    db = SessionLocal()
    reminder = db.query(Reminder).filter(Reminder.user_id == user_id, Reminder.message == message, Reminder.delivered == False).first()
    if not reminder:
        db.close()
        return f"No pending reminder found for '{message}'."
    db.delete(reminder)
    db.commit()
    db.close()
    return f"Reminder for '{message}' has been cancelled."


def save_journal(user_id: int, content: str):
    db = SessionLocal()
    entry = JournalEntry(user_id=user_id, content=content)
    db.add(entry)
    db.commit()
    db.close()
    return "Your journal entry has been saved."


def get_journal(user_id: int, limit: int = 5, timezone: str = "UTC"):
    db = SessionLocal()
    entries = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user_id)
        .order_by(JournalEntry.created_at.desc())
        .limit(limit)
        .all()
    )
    db.close()
    if not entries:
        return "You have no journal entries yet."
    lines = ["Your recent journal entries:"]
    for e in entries:
        lines.append(f"\n[{_to_local(e.created_at, timezone)}]\n{e.content}")
    return "\n".join(lines)


def update_reminder(user_id: int, old_message: str, new_message: str = None, new_minutes: int = None):
    db = SessionLocal()
    reminder = db.query(Reminder).filter(Reminder.user_id == user_id, Reminder.message == old_message, Reminder.delivered == False).first()
    if not reminder:
        db.close()
        return f"No pending reminder found for '{old_message}'."
    if new_message:
        reminder.message = new_message
    if new_minutes is not None:
        reminder.run_at = datetime.utcnow() + timedelta(minutes=new_minutes)
    db.add(reminder)
    db.commit()
    db.close()
    return f"Reminder updated: '{reminder.message}' at {reminder.run_at.strftime('%Y-%m-%d %H:%M:%S')}"