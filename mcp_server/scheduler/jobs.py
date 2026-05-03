from datetime import datetime, timedelta, timezone as dt_tz
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from mcp_server.database import SessionLocal
from mcp_server.models import Reminder, UserPreference, DailyCheckin
from bot.notify import notify_user_with_reminder, notify_user_with_checkin


async def process_reminders(_context=None):
    now = datetime.now(dt_tz.utc)
    print(f"[DEBUG] process_reminders called at {now}")
    db = SessionLocal()
    try:
        # Deliver due reminders
        due = (
            db.query(Reminder)
            .filter(Reminder.run_at <= now.replace(tzinfo=None), Reminder.delivered == False)
            .all()
        )
        print(f"[DEBUG] Found {len(due)} due reminders")
        for reminder in due:
            print(
                f"[DEBUG] Processing reminder: user_id={reminder.user_id}, message='{reminder.message}', run_at={reminder.run_at}"
            )
            await notify_user_with_reminder(reminder.user_id, reminder.message)
            reminder.delivered = True

        # Delete delivered reminders older than 1 month
        cutoff = (now - timedelta(days=30)).replace(tzinfo=None)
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


async def send_daily_checkins(_context=None):
    now_utc = datetime.now(dt_tz.utc)
    db = SessionLocal()
    try:
        prefs = db.query(UserPreference).all()
        for pref in prefs:
            try:
                tz = ZoneInfo(pref.timezone)
            except ZoneInfoNotFoundError:
                tz = ZoneInfo("UTC")

            now_local = now_utc.astimezone(tz)

            # Only fire between 22:00 and 22:29 local time
            if not (now_local.hour == 22 and now_local.minute < 30):
                continue

            today_str = now_local.strftime("%Y-%m-%d")
            already_sent = db.query(DailyCheckin).filter(
                DailyCheckin.user_id == pref.user_id,
                DailyCheckin.date == today_str
            ).first()
            if already_sent:
                continue

            await notify_user_with_checkin(pref.user_id)
            db.add(DailyCheckin(user_id=pref.user_id, date=today_str))
            db.commit()
            print(f"[DEBUG] Sent daily checkin to user_id={pref.user_id} ({pref.timezone})")

    except Exception as e:
        print(f"[ERROR] send_daily_checkins failed: {e}")
    finally:
        db.close()
