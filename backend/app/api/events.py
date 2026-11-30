from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.models import Delivery, Endpoint, Event, User
from app.schemas import EventAccepted, EventCreate, EventDetail, EventOut
from app.workers.tasks import enqueue_delivery

router = APIRouter(prefix="/events", tags=["events"])


def _existing(db: Session, user_id: int, key: str) -> Event | None:
    return db.scalar(
        select(Event).options(selectinload(Event.deliveries)).where(Event.user_id == user_id, Event.idempotency_key == key)
    )


@router.post("", response_model=EventAccepted, status_code=202)
def ingest_event(body: EventCreate, response: Response, user: User = Depends(rate_limit),
                 db: Session = Depends(get_db)):
    """Accept an event and fan it out to every matching endpoint. Returns immediately (202);
    delivery happens in background workers. Send an `idempotency_key` to make retries safe."""
    if body.idempotency_key:
        dup = _existing(db, user.id, body.idempotency_key)
        if dup:
            response.status_code = 200
            return EventAccepted(id=dup.id, deliveries=len(dup.deliveries), duplicate=True)

    event = Event(user_id=user.id, event_type=body.event_type, payload=body.payload,
                  idempotency_key=body.idempotency_key)
    db.add(event)
    try:
        db.flush()
    except IntegrityError:  # two identical requests raced; the unique constraint caught it
        db.rollback()
        dup = _existing(db, user.id, body.idempotency_key)
        response.status_code = 200
        return EventAccepted(id=dup.id, deliveries=len(dup.deliveries), duplicate=True)

    endpoints = db.scalars(select(Endpoint).where(Endpoint.user_id == user.id, Endpoint.is_active.is_(True))).all()
    deliveries = [
        Delivery(event_id=event.id, endpoint_id=ep.id)
        for ep in endpoints
        if not ep.event_types or body.event_type in ep.event_types
    ]
    db.add_all(deliveries)
    db.commit()  # commit BEFORE enqueueing so workers can always find the rows
    for d in deliveries:
        enqueue_delivery(d.id)
    return EventAccepted(id=event.id, deliveries=len(deliveries))


@router.get("", response_model=list[EventOut])
def list_events(event_type: str | None = None, limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(Event).where(Event.user_id == user.id)
    if event_type:
        q = q.where(Event.event_type == event_type)
    return db.scalars(q.order_by(Event.id.desc()).limit(limit).offset(offset)).all()


@router.get("/{event_id}", response_model=EventDetail)
def get_event(event_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ev = db.scalar(select(Event).options(selectinload(Event.deliveries)).where(Event.id == event_id))
    if not ev or ev.user_id != user.id:
        raise HTTPException(404, "Event not found")
    return ev
