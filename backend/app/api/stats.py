from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Delivery, DeliveryAttempt, Endpoint, Event, User, utcnow

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/overview")
def overview(days: int = Query(7, ge=1, le=90), user: User = Depends(get_current_user),
             db: Session = Depends(get_db)):
    since = utcnow() - timedelta(days=days)
    mine = (Endpoint.user_id == user.id, Delivery.created_at >= since)

    by_status = dict(db.execute(
        select(Delivery.status, func.count()).join(Endpoint).where(*mine).group_by(Delivery.status)
    ).all())
    events = db.scalar(select(func.count()).select_from(Event).where(Event.user_id == user.id, Event.created_at >= since))
    avg_ms = db.scalar(
        select(func.avg(DeliveryAttempt.response_ms)).join(Delivery).join(Endpoint)
        .where(Endpoint.user_id == user.id, DeliveryAttempt.created_at >= since)
    )

    rows = db.execute(
        select(func.date(Delivery.created_at), Delivery.status, func.count())
        .join(Endpoint).where(*mine).group_by(func.date(Delivery.created_at), Delivery.status)
    ).all()
    daily = {}
    for day, status, n in rows:
        bucket = daily.setdefault(str(day), {"success": 0, "failed": 0, "pending": 0})
        bucket["success" if status == "success" else "pending" if status == "pending" else "failed"] += n

    series = []
    for i in range(days - 1, -1, -1):
        key = (utcnow() - timedelta(days=i)).date().isoformat()
        series.append({"date": key, **daily.get(key, {"success": 0, "failed": 0, "pending": 0})})

    ok, dead = by_status.get("success", 0), by_status.get("dead", 0)
    return {
        "events": events or 0,
        "deliveries": sum(by_status.values()),
        "success": ok,
        "retrying": by_status.get("retrying", 0),
        "dead": dead,
        "success_rate": round(ok / (ok + dead) * 100, 1) if (ok + dead) else None,
        "avg_response_ms": round(avg_ms) if avg_ms else None,
        "daily": series,
    }
