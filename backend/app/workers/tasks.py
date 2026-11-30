import logging
from datetime import timedelta

from sqlalchemy import or_, select

from app.core.database import SessionLocal
from app.models import Delivery, utcnow
from app.services.delivery import process_delivery
from app.workers.celery_app import celery_app

log = logging.getLogger(__name__)


@celery_app.task(name="deliver_webhook")
def deliver_webhook(delivery_id: int) -> None:
    with SessionLocal() as db:
        delay = process_delivery(db, delivery_id)
    if delay is not None:
        deliver_webhook.apply_async(args=[delivery_id], countdown=delay)


def enqueue_delivery(delivery_id: int) -> None:
    """Best effort: if the broker is down the row stays pending and `requeue_stuck` picks it up."""
    try:
        deliver_webhook.delay(delivery_id)
    except Exception:
        log.exception("could not enqueue delivery %s", delivery_id)


@celery_app.task(name="requeue_stuck")
def requeue_stuck() -> int:
    """Safety net (outbox pattern): re-enqueue deliveries whose task was lost. Delivery is at-least-once."""
    now = utcnow()
    with SessionLocal() as db:
        stuck = db.scalars(
            select(Delivery.id).where(
                or_(
                    (Delivery.status == "pending") & (Delivery.created_at < now - timedelta(minutes=2)),
                    (Delivery.status == "retrying") & (Delivery.next_retry_at < now - timedelta(minutes=10)),
                )
            ).limit(500)
        ).all()
    for delivery_id in stuck:
        deliver_webhook.delay(delivery_id)
    return len(stuck)
