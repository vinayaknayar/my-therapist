from apscheduler.schedulers.background import BackgroundScheduler
from mcp_server.scheduler.jobs import process_reminders

def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        process_reminders,
        trigger="interval",
        seconds=30
    )
    scheduler.start()
    return scheduler
