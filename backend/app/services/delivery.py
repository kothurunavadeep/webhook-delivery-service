"""Core delivery logic. Free of Celery imports so it is trivial to unit test."""
import json
import logging
import time
from datetime import timedelta

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import sign_payload, validate_public_url
from app.models import Delivery, DeliveryAttempt, utcnow

log = logging.getLogger(__name__)


def build_body(delivery: Delivery) -> str:
    ev = delivery.event
    return json.dumps(
        {"id": ev.id, "type": ev.event_type, "created_at": ev.created_at.isoformat(), "data": ev.payload},
        separators=(",", ":"),
        default=str,
    )


def process_delivery(db: Session, delivery_id: int) -> int | None:
    """Attempt one delivery. Returns the retry delay in seconds, or None if no retry is needed."""
    delivery = db.get(Delivery, delivery_id)
    if not delivery or delivery.status in ("success", "dead"):
        return None
    endpoint = delivery.endpoint

    if not endpoint.is_active:
        delivery.status = "dead"
        db.commit()
        return None

    body = build_body(delivery)
    timestamp = int(time.time())
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Relay-Webhooks/1.0",
        "X-Relay-Event-Id": str(delivery.event_id),
        "X-Relay-Delivery-Id": str(delivery.id),
        "X-Relay-Timestamp": str(timestamp),
        "X-Relay-Signature": "v1=" + sign_payload(endpoint.secret, timestamp, body),
    }

    ok, status_code, error, snippet = False, None, None, None
    started = time.perf_counter()
    try:
        validate_public_url(endpoint.url)
        resp = httpx.post(
            endpoint.url, content=body, headers=headers,
            timeout=settings.delivery_timeout_seconds, follow_redirects=False,
        )
        status_code, snippet = resp.status_code, resp.text[:500]
        ok = 200 <= resp.status_code < 300
        if not ok:
            error = f"Endpoint responded with HTTP {resp.status_code}"
    except Exception as exc:  # network errors, timeouts, blocked URLs
        error = f"{type(exc).__name__}: {exc}"[:500]
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    delivery.attempt_count += 1
    delivery.last_status_code = status_code
    db.add(DeliveryAttempt(
        delivery_id=delivery.id, attempt_number=delivery.attempt_count, success=ok,
        status_code=status_code, response_ms=elapsed_ms, error=error, response_body=snippet,
    ))

    if ok:
        delivery.status, delivery.next_retry_at = "success", None
        endpoint.consecutive_failures = 0
        db.commit()
        return None

    endpoint.consecutive_failures += 1
    if endpoint.is_active and endpoint.consecutive_failures >= settings.auto_disable_after:
        endpoint.is_active = False
        endpoint.disabled_reason = f"Disabled after {endpoint.consecutive_failures} consecutive failed deliveries"
        log.warning("endpoint %s auto-disabled", endpoint.id)

    schedule = settings.backoff
    if delivery.attempt_count > len(schedule):  # retries exhausted -> dead-letter
        delivery.status, delivery.next_retry_at = "dead", None
        db.commit()
        return None

    delay = schedule[delivery.attempt_count - 1]
    delivery.status = "retrying"
    delivery.next_retry_at = utcnow() + timedelta(seconds=delay)
    db.commit()
    return delay
