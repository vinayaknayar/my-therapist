import logging
from zoneinfo import ZoneInfo
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CallbackQueryHandler
from .mcp_client import send_message_to_mcp, journal_refine, journal_save, set_user_timezone, get_user_timezone


logger = logging.getLogger(__name__)

GATHERING, CONFIRMING = range(2)

# Curated region → timezones map
TIMEZONE_OPTIONS = {
    "🌏 Asia": [
        "Asia/Kolkata", "Asia/Dubai", "Asia/Singapore", "Asia/Tokyo",
        "Asia/Shanghai", "Asia/Bangkok", "Asia/Karachi", "Asia/Dhaka",
        "Asia/Colombo", "Asia/Kathmandu",
    ],
    "🌍 Europe": [
        "Europe/London", "Europe/Paris", "Europe/Berlin", "Europe/Moscow",
        "Europe/Istanbul", "Europe/Rome", "Europe/Madrid", "Europe/Amsterdam",
    ],
    "🌎 Americas": [
        "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles",
        "America/Toronto", "America/Vancouver", "America/Sao_Paulo", "America/Mexico_City",
    ],
    "🌍 Africa": [
        "Africa/Cairo", "Africa/Lagos", "Africa/Nairobi", "Africa/Johannesburg",
    ],
    "🌏 Pacific": [
        "Pacific/Auckland", "Pacific/Sydney", "Pacific/Honolulu", "Australia/Melbourne",
    ],
    "🌐 UTC": ["UTC"],
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    timezone = await get_user_timezone(user_id)

    await update.message.reply_text(
        "👋 Hi! I'm PICO — your very own personal companion.\n\n"
        "I'm here for you whenever you need to talk, reflect, or just let it out. "
        "Think of me as your dear diary — I can help you journal your thoughts, "
        "keep track of how you're feeling, and set reminders so you never miss what matters.\n\n"
        "You can talk to me freely, anytime. 💛"
    )

    if timezone == "UTC":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(region, callback_data=f"tz_region:{region}")]
            for region in TIMEZONE_OPTIONS
        ])
        await update.message.reply_text(
            "One quick thing — what's your timezone? This helps me remind you at the right time. 🕐\n\nSelect your region:",
            reply_markup=keyboard
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start - Start the bot\n"
        "/journal - Write a journal entry with my help\n"
        "/timezone - Set your timezone\n"
        "/help - Show help\n\n"
        "Just type any message to chat."
    )


async def timezone_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    current = await get_user_timezone(update.effective_user.id)
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(region, callback_data=f"tz_region:{region}")]
        for region in TIMEZONE_OPTIONS
    ])
    await update.message.reply_text(
        f"Your current timezone is *{current}*.\n\nSelect your region:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def timezone_region_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    region = query.data.split(":", 1)[1]
    zones = TIMEZONE_OPTIONS.get(region, [])

    # Build 2-column keyboard of timezone options
    rows = []
    for i in range(0, len(zones), 2):
        row = [InlineKeyboardButton(zones[i], callback_data=f"tz_set:{zones[i]}")]
        if i + 1 < len(zones):
            row.append(InlineKeyboardButton(zones[i + 1], callback_data=f"tz_set:{zones[i + 1]}"))
        rows.append(row)
    rows.append([InlineKeyboardButton("« Back", callback_data="tz_back")])

    await query.edit_message_text(
        f"Select your timezone in *{region}*:",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="Markdown"
    )


async def timezone_set_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    tz_name = query.data.split(":", 1)[1]
    user_id = query.from_user.id
    await set_user_timezone(user_id, tz_name)

    from datetime import datetime, timezone as dt_tz
    now_utc = datetime.now(dt_tz.utc)
    now_local = now_utc.astimezone(ZoneInfo(tz_name))
    offset = now_local.strftime("%Z (UTC%z)")

    await query.edit_message_text(
        f"✅ Timezone set to *{tz_name}* — {offset}\n\n"
        "Reminders and journal entries will now show in your local time.",
        parse_mode="Markdown"
    )


async def timezone_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    current = await get_user_timezone(query.from_user.id)
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(region, callback_data=f"tz_region:{region}")]
        for region in TIMEZONE_OPTIONS
    ])
    await query.edit_message_text(
        f"Your current timezone is *{current}*.\n\nSelect your region:",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text
    user_id = update.effective_user.id
    timezone = await get_user_timezone(user_id)

    from datetime import datetime, timezone as dt_tz
    now_local = datetime.now(dt_tz.utc).astimezone(ZoneInfo(timezone))
    current_datetime = now_local.strftime("%Y-%m-%d %H:%M %A")  # e.g. "2026-05-03 21:45 Sunday"

    await update.message.chat.send_action("typing")

    try:
        mcp_response = await send_message_to_mcp(user_id, user_message, timezone=timezone, current_datetime=current_datetime)
        reply = mcp_response.get("reply", "⚠️ No response from agent")
    except Exception as e:
        if hasattr(e, "response") and hasattr(e.response, "json"):
            try:
                error_detail = e.response.json().get("detail")
                reply = f"❌ {error_detail}" if error_detail else "❌ Error contacting MCP server"
            except Exception:
                reply = "❌ Error contacting MCP server"
        else:
            reply = "❌ Error contacting MCP server"

    await update.message.reply_text(reply)


# --- Journal ConversationHandler ---

async def journal_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["journal_history"] = []
    context.user_data["journal_draft"] = None

    await update.message.reply_text(
        "📓 Let's write a journal entry together.\n\n"
        "What's on your mind? Start by telling me what happened or how you're feeling.",
        reply_markup=ReplyKeyboardRemove()
    )
    return GATHERING


async def journal_gather(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_message = update.message.text
    history = context.user_data.get("journal_history", [])

    await update.message.chat.send_action("typing")

    try:
        result = await journal_refine(user_id, history, user_message)
    except Exception:
        await update.message.reply_text("❌ Something went wrong. Try /journal again.")
        return ConversationHandler.END

    history.append({"role": "user", "content": user_message})

    if result["status"] == "ready":
        draft = result["entry"]
        context.user_data["journal_draft"] = draft
        context.user_data["journal_history"] = history

        keyboard = ReplyKeyboardMarkup(
            [["✅ Save it", "✏️ Edit it", "❌ Discard"]],
            one_time_keyboard=True,
            resize_keyboard=True
        )
        await update.message.reply_text(
            f"Here's your journal entry:\n\n_{draft}_\n\nShall I save it?",
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        return CONFIRMING
    else:
        reply = result["reply"]
        history.append({"role": "assistant", "content": reply})
        context.user_data["journal_history"] = history
        await update.message.reply_text(reply)
        return GATHERING


async def journal_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    choice = update.message.text.strip()
    draft = context.user_data.get("journal_draft", "")

    if "Save" in choice:
        try:
            await journal_save(user_id, draft)
        except Exception:
            await update.message.reply_text(
                "❌ Couldn't save. Try again later.",
                reply_markup=ReplyKeyboardRemove()
            )
            return ConversationHandler.END

        await update.message.reply_text(
            "✅ Saved to your journal.\n\nYou can ask me to show your past entries anytime.",
            reply_markup=ReplyKeyboardRemove()
        )
        _clear_journal_state(context)
        return ConversationHandler.END

    elif "Edit" in choice:
        await update.message.reply_text(
            "Sure — tell me what to change or add.",
            reply_markup=ReplyKeyboardRemove()
        )
        return GATHERING

    else:
        await update.message.reply_text(
            "No worries — entry discarded. Feel free to chat anytime.",
            reply_markup=ReplyKeyboardRemove()
        )
        _clear_journal_state(context)
        return ConversationHandler.END


async def journal_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    _clear_journal_state(context)
    await update.message.reply_text(
        "Journal cancelled. You can start again with /journal.",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END


def _clear_journal_state(context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("journal_history", None)
    context.user_data.pop("journal_draft", None)


# --- Daily check-in callbacks ---

async def checkin_yes_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Great! Let's do it. 📓")
    context.user_data["journal_history"] = []
    context.user_data["journal_draft"] = None
    await context.bot.send_message(
        chat_id=query.from_user.id,
        text="What's on your mind? Tell me what happened today or how you're feeling.",
    )
    return GATHERING


async def checkin_no_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("No worries — rest well. I'm here if you need me. 🌙")


async def reminder_done_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("✅ Great job! Reminder marked as done.")


async def reminder_snooze_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from datetime import datetime, timezone as dt_tz, timedelta
    from mcp_server.database import SessionLocal
    from mcp_server.models import Reminder

    query = update.callback_query
    await query.answer()

    # Re-open the reminder 10 minutes from now
    snooze_until = datetime.now(dt_tz.utc) + timedelta(minutes=10)
    original_text = query.message.text.replace("⏰ Reminder: ", "")

    db = SessionLocal()
    try:
        reminder = Reminder(
            user_id=query.from_user.id,
            message=original_text,
            run_at=snooze_until.replace(tzinfo=None),
        )
        db.add(reminder)
        db.commit()
    finally:
        db.close()

    await query.edit_message_text(f"⏰ Snoozed! I'll remind you about \"{original_text}\" in 10 minutes.")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Exception while handling an update:", exc_info=context.error)
