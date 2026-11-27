"""Follow-up reminders.

`send_due_reminders` finds applications whose follow-up date has arrived and
emails each user ONE digest. `reminder_loop` runs it forever in the background
(started from main.py). It's a plain asyncio loop instead of Celery to keep the
project simple; the trade-off is that it runs inside the API process.
"""

import asyncio
import logging
from collections import defaultdict
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal
from app.models import WAITING_STATUSES, Application, User
from app.services.email import send_email

log = logging.getLogger("jobtrack.reminders")


def due_applications_query(user_id: int | None = None, today: date | None = None):
    today = today or date.today()
    stmt = select(Application).where(
        Application.follow_up_date.is_not(None),
        Application.follow_up_date <= today,
        Application.status.in_(WAITING_STATUSES),
    )
    if user_id is not None:
        stmt = stmt.where(Application.user_id == user_id)
    return stmt.order_by(Application.follow_up_date)


def send_due_reminders(db: Session, today: date | None = None) -> int:
    """Send digest emails. Returns how many applications were reminded about."""
    stmt = due_applications_query(today=today).where(Application.reminder_sent.is_(False))
    due = db.scalars(stmt).all()

    by_user: dict[int, list[Application]] = defaultdict(list)
    for app in due:
        by_user[app.user_id].append(app)

    count = 0
    for user_id, apps in by_user.items():
        user = db.get(User, user_id)
        if user is None:
            continue
        if user.email_reminders:
            lines = [f"- {a.role} at {a.company} (status: {a.status}, due {a.follow_up_date})" for a in apps]
            body = (
                f"Hi {user.full_name or 'there'},\n\n"
                f"Time to follow up on {len(apps)} application(s):\n\n"
                + "\n".join(lines)
                + "\n\nA short, polite check-in email to the recruiter goes a long way.\n\n- JobTrack"
            )
            if not send_email(user.email, f"JobTrack: {len(apps)} follow-up(s) due", body):
                continue  # try again next cycle
        for a in apps:
            a.reminder_sent = True
        count += len(apps)
    db.commit()
    return count


def _run_once() -> None:
    with SessionLocal() as db:
        n = send_due_reminders(db)
        if n:
            log.info("Sent reminders for %d application(s)", n)


async def reminder_loop() -> None:
    interval = get_settings().reminder_check_interval_seconds
    while True:
        try:
            await asyncio.to_thread(_run_once)  # DB work is blocking -> run in a thread
        except Exception:  # never let one bad run kill the loop
            log.exception("Reminder run failed")
        await asyncio.sleep(interval)
