import time
from mcp_server.scheduler.scheduler import start_scheduler

def run():
    scheduler = start_scheduler()
    print("🕒 Scheduler running")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        scheduler.shutdown()

if __name__ == "__main__":
    run()
