from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Delivery, Endpoint, User
from app.schemas import DeliveryOut
from app.workers.tasks import enqueue_delivery

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


def _out(d: Delivery) -> DeliveryOut:
    return DeliveryOut(
        id=d.id, event_id=d.event_id, endpoint_id=d.endpoint_id, status=d.status, attempt_count=d.attempt_count,
        next_retry_at=d.next_retry_at, last_status_code=d.last_status_code, created_at=d.created_at,
        event_type=d.event.event_type, endpoint_url=d.endpoint.url, attempts=d.attempts,
    )


def _load():
    return select(Delivery).join(Endpoint).options(
        selectinload(Delivery.attempts), selectinload(Delivery.event), selectinload(Delivery.endpoint)
    )


@router.get("", response_model=list[DeliveryOut])
def list_deliveries(status: str | None = None, endpoint_id: int | None = None, event_id: int | None = None,
                    limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = _load().where(Endpoint.user_id == user.id)
    if status:
        q = q.where(Delivery.status == status)
    if endpoint_id:
        q = q.where(Delivery.endpoint_id == endpoint_id)
    if event_id:
        q = q.where(Delivery.event_id == event_id)
    return [_out(d) for d in db.scalars(q.order_by(Delivery.id.desc()).limit(limit).offset(offset)).all()]


def _owned(db: Session, user: User, delivery_id: int) -> Delivery:
    d = db.scalar(_load().where(Delivery.id == delivery_id, Endpoint.user_id == user.id))
    if not d:
        raise HTTPException(404, "Delivery not found")
    return d


@router.get("/{delivery_id}", response_model=DeliveryOut)
def get_delivery(delivery_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _out(_owned(db, user, delivery_id))


@router.post("/{delivery_id}/replay", response_model=DeliveryOut, status_code=202)
def replay_delivery(delivery_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Manually re-send a delivery (e.g. after fixing a broken endpoint). Resets the retry budget."""
    d = _owned(db, user, delivery_id)
    if not d.endpoint.is_active:
        raise HTTPException(409, "Endpoint is disabled. Re-enable it before replaying.")
    d.status, d.attempt_count, d.next_retry_at = "pending", 0, None
    db.commit()
    enqueue_delivery(d.id)
    return _out(d)
