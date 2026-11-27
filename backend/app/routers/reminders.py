from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from app.deps import DB, CurrentUser, OwnedApplication
from app.models import WAITING_STATUSES
from app.schemas import ApplicationSummary, ReminderOut
from app.services.reminders import due_applications_query

router = APIRouter(prefix="/reminders", tags=["reminders"])


@router.get("", response_model=list[ReminderOut])
def list_due(user: CurrentUser, db: DB) -> list[ReminderOut]:
    today = date.today()
    apps = db.scalars(due_applications_query(user_id=user.id, today=today)).all()
    return [
        ReminderOut(
            id=a.id,
            company=a.company,
            role=a.role,
            status=a.status,
            follow_up_date=a.follow_up_date,
            days_overdue=(today - a.follow_up_date).days,
        )
        for a in apps
    ]


@router.post("/{app_id}/snooze", response_model=ApplicationSummary)
def snooze(app: OwnedApplication, db: DB, days: int = Query(default=7, ge=1, le=90)):
    if app.status not in WAITING_STATUSES:
        raise HTTPException(status_code=400, detail="Only active applications have reminders")
    app.follow_up_date = date.today() + timedelta(days=days)
    app.reminder_sent = False
    db.commit()
    return app


@router.post("/{app_id}/dismiss", response_model=ApplicationSummary)
def dismiss(app: OwnedApplication, db: DB):
    app.follow_up_date = None
    db.commit()
    return app
