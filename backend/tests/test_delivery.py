import hashlib
import hmac

import httpx

from app.core.database import SessionLocal
from app.core.security import sign_payload
from app.models import Delivery, Endpoint, Event, User
from app.services.delivery import process_delivery


def make_delivery(db, url="https://example.com/hook"):
    user = User(email="t@t.com", password_hash="x")
    db.add(user)
    db.flush()
    ep = Endpoint(user_id=user.id, url=url, secret="whsec_test", event_types=[])
    ev = Event(user_id=user.id, event_type="order.paid", payload={"amount": 5})
    db.add_all([ep, ev])
    db.flush()
    d = Delivery(event_id=ev.id, endpoint_id=ep.id)
    db.add(d)
    db.commit()
    return d, ep


def fake_post(status):
    def _post(url, content, headers, **_):
        _post.calls.append((content, headers))
        return httpx.Response(status, text="ok", request=httpx.Request("POST", url))
    _post.calls = []
    return _post


def test_signature_is_verifiable(monkeypatch):
    post = fake_post(200)
    monkeypatch.setattr("app.services.delivery.httpx.post", post)
    with SessionLocal() as db:
        d, _ = make_delivery(db)
        assert process_delivery(db, d.id) is None
        assert d.status == "success"
    body, headers = post.calls[0]
    ts = int(headers["X-Relay-Timestamp"])
    expected = hmac.new(b"whsec_test", f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    assert headers["X-Relay-Signature"] == f"v1={expected}" == "v1=" + sign_payload("whsec_test", ts, body)


def test_retries_then_dead_letter(monkeypatch):
    monkeypatch.setattr("app.services.delivery.httpx.post", fake_post(500))
    with SessionLocal() as db:
        d, _ = make_delivery(db)
        assert process_delivery(db, d.id) == 1      # BACKOFF_SECONDS=1,2
        assert d.status == "retrying"
        assert process_delivery(db, d.id) == 2
        assert process_delivery(db, d.id) is None   # retries exhausted
        assert d.status == "dead" and d.attempt_count == 3 and len(d.attempts) == 3


def test_endpoint_auto_disabled_after_consecutive_failures(monkeypatch):
    monkeypatch.setattr("app.services.delivery.httpx.post", fake_post(503))
    with SessionLocal() as db:
        d, ep = make_delivery(db)
        for _ in range(3):
            process_delivery(db, d.id)
        d2 = Delivery(event_id=d.event_id, endpoint_id=ep.id)
        db.add(d2)
        db.commit()
        process_delivery(db, d2.id)  # 4th consecutive failure
        assert ep.is_active is False and "consecutive" in ep.disabled_reason


def test_success_resets_failure_counter(monkeypatch):
    with SessionLocal() as db:
        d, ep = make_delivery(db)
        ep.consecutive_failures = 3
        db.commit()
        monkeypatch.setattr("app.services.delivery.httpx.post", fake_post(204))
        process_delivery(db, d.id)
        assert ep.consecutive_failures == 0
