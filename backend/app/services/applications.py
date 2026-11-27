"""Business rules for applications, kept out of the routers so they're easy to test.

Rules:
- Every status change is recorded in StatusChange (that's what powers the funnel).
- Moving into a "waiting" status (applied / oa / interview) schedules a follow-up
  reminder N days out; moving out of it (offer / rejected / wishlist) clears it.
- Moving to "applied" with no applied_date fills in today.
"""

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import WAITING_STATUSES, Application, StatusChange


def today() -> date:
    return date.today()


def next_position(db: Session, user_id: int, status: str) -> int:
    current_max = db.scalar(
        select(func.max(Application.position)).where(
            Application.user_id == user_id, Application.status == status
        )
    )
    return 0 if current_max is None else current_max + 1


def default_follow_up(start: date | None = None) -> date:
    return (start or today()) + timedelta(days=get_settings().default_follow_up_days)


def apply_status_change(db: Session, app: Application, new_status: str) -> None:
    """Change status + run the side effects. No-op if status is unchanged."""
    old_status = app.status
    if new_status == old_status:
        return
    app.status = new_status
    db.add(StatusChange(application=app, from_status=old_status, to_status=new_status))

    if new_status != "wishlist" and app.applied_date is None:
        app.applied_date = today()

    if new_status in WAITING_STATUSES:
        app.follow_up_date = default_follow_up()
        app.reminder_sent = False
    else:
        app.follow_up_date = None


def reorder_column(db: Session, user_id: int, status: str, moving: Application | None, index: int):
    """Renumber a Kanban column 0..n, inserting `moving` at `index` (if given)."""
    others = db.scalars(
        select(Application)
        .where(Application.user_id == user_id, Application.status == status)
        .order_by(Application.position, Application.id)
    ).all()
    others = [a for a in others if moving is None or a.id != moving.id]
    if moving is not None:
        index = max(0, min(index, len(others)))
        others.insert(index, moving)
    for i, a in enumerate(others):
        a.position = i
