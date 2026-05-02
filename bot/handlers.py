import logging
from zoneinfo import ZoneInfo
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, CallbackQueryHandler
from .mcp_client import send_message_to_mcp, journal_refine, journal_save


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
    await update.message.reply_text(
        "👋 Hi! I'm Maya.\n\n"
        "You can talk to me freely.\n"
        "Type /help to see commands."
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
    current = context.user_data.get("timezone", "UTC")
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
    context.user_data["timezone"] = tz_name

    # Show offset for clarity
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

    current = context.user_data.get("timezone", "UTC")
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
    timezone = context.user_data.get("timezone", "UTC")

    await update.message.chat.send_action("typing")

    try:
        mcp_response = await send_message_to_mcp(user_id, user_message, timezone=timezone)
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


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Exception while handling an update:", exc_info=context.error)
