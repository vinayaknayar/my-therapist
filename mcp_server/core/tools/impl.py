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
def create_reminder(user_id: int, message: str, run_at: str, timezone: str = "UTC"):
    # run_at is an ISO datetime string in the user's local timezone e.g. "2026-05-07T17:00:00"
    try:
        tz = ZoneInfo(timezone)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("UTC")
    local_dt = datetime.fromisoformat(run_at).replace(tzinfo=tz)
    utc_dt = local_dt.astimezone(dt_timezone.utc).replace(tzinfo=None)
    print(f"[DEBUG] Creating reminder for user_id={user_id}, message='{message}', run_at={utc_dt} UTC")
    db = SessionLocal()
    reminder = Reminder(user_id=user_id, message=message, run_at=utc_dt)
    db.add(reminder)
    db.commit()
    db.close()
    return f"saved:{_to_local(utc_dt, timezone)}"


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


def _cosine_similarity(a: list, b: list) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(x * x for x in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def save_journal(user_id: int, content: str):
    import json
    from mcp_server.core.embeddings import embed_text
    db = SessionLocal()
    embedding = embed_text(content)
    entry = JournalEntry(
        user_id=user_id,
        content=content,
        embedding=json.dumps(embedding) if embedding else None,
    )
    db.add(entry)
    db.commit()
    db.close()
    return "Your journal entry has been saved."


def search_journal(user_id: int, query: str, timezone: str = "UTC", limit: int = 3):
    import json
    from mcp_server.core.embeddings import embed_text
    query_embedding = embed_text(query)
    if query_embedding is None:
        return "Search is unavailable right now."

    db = SessionLocal()
    entries = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user_id, JournalEntry.embedding.is_not(None))
        .all()
    )
    db.close()

    if not entries:
        return "No matching journal entries found."

    scored = []
    for e in entries:
        try:
            emb = json.loads(e.embedding)
            scored.append((e, _cosine_similarity(query_embedding, emb)))
        except Exception:
            continue

    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[:limit]

    lines = [f'Journal entries matching "{query}":']
    for e, _ in top:
        lines.append(f"\n[{_to_local(e.created_at, timezone)}]\n{e.content}")
    return "\n".join(lines)


def get_journal(user_id: int, limit: int = 5, timezone: str = "UTC", date: str = None):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    db = SessionLocal()
    query = db.query(JournalEntry).filter(JournalEntry.user_id == user_id)

    if date:
        # Filter entries whose local date matches the requested date
        try:
            tz = ZoneInfo(timezone)
        except ZoneInfoNotFoundError:
            tz = ZoneInfo("UTC")
        entries = query.order_by(JournalEntry.created_at.asc()).all()
        entries = [
            e for e in entries
            if e.created_at.replace(tzinfo=dt_timezone.utc).astimezone(tz).strftime("%Y-%m-%d") == date
        ]
        db.close()
        if not entries:
            return f"No journal entries found for {date}."
        lines = [f"Journal entries for {date}:"]
    else:
        entries = query.order_by(JournalEntry.created_at.desc()).limit(limit).all()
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