"""Turn a user's applications into dashboard numbers.

Funnel idea: each positive stage has a rank (applied=1 ... offer=4). For every
application we take the highest rank it EVER reached (from its status history),
so an app that went applied -> interview -> rejected still counts as "reached
interview". Then the funnel is: how many apps reached rank >= N.
"""

from collections import Counter
from datetime import date, timedelta

from app.models import Application, Status
from app.schemas import FunnelStage, StatsOut, WeekCount

FUNNEL = [Status.APPLIED, Status.OA, Status.INTERVIEW, Status.OFFER]
RANK = {s.value: i + 1 for i, s in enumerate(FUNNEL)}  # applied=1 .. offer=4


def _max_rank(app: Application) -> int:
    seen = {app.status} | {c.to_status for c in app.status_changes}
    return max((RANK.get(s, 0) for s in seen), default=0)


def _ever_rejected(app: Application) -> bool:
    return app.status == Status.REJECTED.value or any(
        c.to_status == Status.REJECTED.value for c in app.status_changes
    )


def _week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())  # Monday


def compute_stats(apps: list[Application], weeks: int = 12, today: date | None = None) -> StatsOut:
    today = today or date.today()
    by_status = Counter(a.status for a in apps)
    for s in Status:
        by_status.setdefault(s.value, 0)

    submitted = [a for a in apps if a.status != Status.WISHLIST.value or _max_rank(a) > 0]
    ranks = [_max_rank(a) for a in submitted]
    n = len(submitted)

    # Applications per week (by applied date), last `weeks` weeks including this one.
    this_week = _week_start(today)
    buckets = {this_week - timedelta(weeks=i): 0 for i in range(weeks - 1, -1, -1)}
    for a in submitted:
        d = a.applied_date or a.created_at.date()
        wk = _week_start(d)
        if wk in buckets:
            buckets[wk] += 1
    per_week = [WeekCount(week_start=k, count=v) for k, v in buckets.items()]

    funnel = [FunnelStage(status=s, count=sum(1 for r in ranks if r >= RANK[s.value])) for s in FUNNEL]

    def rate(k: int) -> float:
        return round(k / n, 3) if n else 0.0

    responded = sum(1 for a, r in zip(submitted, ranks, strict=False) if r >= 2 or _ever_rejected(a))

    # Stuck stage = the stage with the worst conversion to the next one.
    stuck = None
    worst = -1.0
    for cur, nxt in zip(funnel, funnel[1:], strict=False):
        if cur.count == 0:
            continue
        drop = 1 - nxt.count / cur.count
        if drop > worst:
            worst, stuck = drop, cur.status
    if worst <= 0:
        stuck = None

    active = sum(by_status[s] for s in ("applied", "oa", "interview"))
    return StatsOut(
        total=len(apps),
        active=active,
        by_status=dict(by_status),
        per_week=per_week,
        funnel=funnel,
        response_rate=rate(responded),
        interview_rate=rate(sum(1 for r in ranks if r >= 3)),
        offer_rate=rate(sum(1 for r in ranks if r >= 4)),
        stuck_stage=stuck,
    )
