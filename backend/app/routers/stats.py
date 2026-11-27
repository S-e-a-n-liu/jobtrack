from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.deps import DB, CurrentUser
from app.models import Application
from app.schemas import StatsOut
from app.services.stats import compute_stats

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(user: CurrentUser, db: DB) -> StatsOut:
    apps = db.scalars(
        select(Application)
        .where(Application.user_id == user.id)
        .options(selectinload(Application.status_changes))  # avoid N+1 queries
    ).all()
    return compute_stats(list(apps))
