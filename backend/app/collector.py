"""Separate Docker process recording Steam online every COLLECTION_INTERVAL seconds.

Tracks only explicit user-selected games, never the whole catalog.
If Steam errors, keeps prior history intact and retries at next cycle.
"""
import logging
import os
import signal
import threading
import time

from app.services.updates import update_online
from app.tracking import ensure_tracking_table, list_tracked

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("steam-collector")
stop_event = threading.Event()


def stop(_signum, _frame):
    stop_event.set()


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    interval = max(60, int(os.getenv("COLLECTION_INTERVAL_SECONDS", "300")))
    delay = max(0.0, float(os.getenv("COLLECTION_GAME_DELAY_SECONDS", "1.0")))
    log.info("Collector started: interval=%ss (online only)", interval)
    ensure_tracking_table()
    while not stop_event.is_set():
        began = time.monotonic()
        try:
            games = list_tracked()
            if not games:
                log.info("No tracked games; select games and press Start tracking in Streamlit")
            for game in games:
                if stop_event.is_set():
                    break
                app_id = int(game["app_id"])
                try:
                    result = update_online(app_id)
                    log.info("%s (%s): %s online", game["name"], app_id, result["player_count"])
                except Exception:
                    log.exception("Failed to collect AppID %s; retry in next cycle", app_id)
                if delay:
                    stop_event.wait(delay)
        except Exception:
            log.exception("Collector cycle failed; will retry")
        remaining = max(0, interval - (time.monotonic() - began))
        stop_event.wait(remaining)
    log.info("Collector stopped")


if __name__ == "__main__":
    main()
