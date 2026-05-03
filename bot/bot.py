import warnings
from telegram.warnings import PTBUserWarning
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    PicklePersistence,
    filters,
)

warnings.filterwarnings(
    "ignore",
    message="If 'per_message=False'",
    category=PTBUserWarning,
)

from .config import TELEGRAM_BOT_TOKEN
from .handlers import (
    error_handler,
    help_command,
    handle_message,
    start,
    timezone_command,
    timezone_region_callback,
    timezone_set_callback,
    timezone_back_callback,
    journal_start,
    journal_gather,
    journal_confirm,
    journal_cancel,
    checkin_yes_callback,
    checkin_no_callback,
    reminder_done_callback,
    reminder_snooze_callback,
    GATHERING,
    CONFIRMING,
)
from mcp_server.scheduler.jobs import process_reminders, send_daily_checkins


def main():
    persistence = PicklePersistence(filepath="bot_data.pkl")

    app = (
        ApplicationBuilder()
        .token(TELEGRAM_BOT_TOKEN)
        .persistence(persistence)
        .build()
    )

    journal_handler = ConversationHandler(
        entry_points=[
            CommandHandler("journal", journal_start),
            CallbackQueryHandler(checkin_yes_callback, pattern="^checkin_yes$"),
        ],
        states={
            GATHERING: [MessageHandler(filters.TEXT & ~filters.COMMAND, journal_gather)],
            CONFIRMING: [MessageHandler(filters.TEXT & ~filters.COMMAND, journal_confirm)],
        },
        fallbacks=[CommandHandler("cancel", journal_cancel)],
        per_message=False,
        persistent=True,
        name="journal_conversation",
    )

    app.add_error_handler(error_handler)
    app.add_handler(journal_handler)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("timezone", timezone_command))
    app.add_handler(CallbackQueryHandler(timezone_region_callback, pattern="^tz_region:"))
    app.add_handler(CallbackQueryHandler(timezone_set_callback, pattern="^tz_set:"))
    app.add_handler(CallbackQueryHandler(timezone_back_callback, pattern="^tz_back$"))
    app.add_handler(CallbackQueryHandler(checkin_no_callback, pattern="^checkin_no$"))
    app.add_handler(CallbackQueryHandler(reminder_done_callback, pattern="^reminder_done$"))
    app.add_handler(CallbackQueryHandler(reminder_snooze_callback, pattern="^reminder_snooze$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.job_queue.run_repeating(process_reminders, interval=30, first=10)
    app.job_queue.run_repeating(send_daily_checkins, interval=60, first=15)

    print("🤖 Telegram bot started...")
    app.run_polling()
