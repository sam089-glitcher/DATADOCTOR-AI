"""Single dispatcher. Durable queue with database locks, retries and idempotency keys."""
import logging
from pathlib import Path
from tempfile import gettempdir
import time
from app.core.database import SessionLocal
from app.models.entities import utcnow
from app.services.lifecycle import drain, expire_reports
from app.services.notifications import summaries, deliver_one


def run():
    next_summary = next_cleanup = 0
    while True:
        try:
            (Path(gettempdir()) / "dd-notify").touch()
            if time.monotonic() >= next_cleanup:
                next_cleanup = time.monotonic() + 60
                try:
                    with SessionLocal() as db:
                        expire_reports(db)
                    drain()
                except Exception as error:
                    logging.error("Cleanup unavailable (%s)", type(error).__name__)
            with SessionLocal() as db:
                if time.monotonic() >= next_summary:
                    summaries(db, utcnow())
                    next_summary = time.monotonic() + 900
                sent = deliver_one(db, utcnow())
            if not sent:
                time.sleep(5)
        except Exception as error:
            logging.error("Notification cycle failed (%s)", type(error).__name__)
            time.sleep(10)


if __name__ == "__main__":
    run()
