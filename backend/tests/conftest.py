import os

# Must be set before the app is imported.
os.environ.update(
    DATABASE_URL="sqlite:///./test.db",
    ALLOW_PRIVATE_URLS="true",
    BACKOFF_SECONDS="1,2",
    AUTO_DISABLE_AFTER="4",
)

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.main import app


class _FakeRedis:
    def __init__(self):
        self.counts = {}

    def incr(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    def expire(self, *_):
        pass


@pytest.fixture(autouse=True)
def _db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _no_broker(monkeypatch):
    """Never touch Redis/Celery in tests; capture enqueued delivery ids instead."""
    queued: list[int] = []
    monkeypatch.setattr("app.api.events.enqueue_delivery", queued.append)
    monkeypatch.setattr("app.api.deliveries.enqueue_delivery", queued.append)
    monkeypatch.setattr("app.core.rate_limit._client", _FakeRedis())
    return queued


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth(client):
    r = client.post("/api/v1/auth/register", json={"email": "dev@example.com", "password": "supersecret1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def api_key(client, auth):
    return client.post("/api/v1/api-keys", json={"name": "test"}, headers=auth).json()["key"]
