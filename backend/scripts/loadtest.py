"""Locust load test for event ingestion:  locust -f scripts/loadtest.py --host http://localhost:8000
Set API_KEY to a key created in the dashboard."""
import os
import uuid

from locust import HttpUser, between, task


class Ingest(HttpUser):
    wait_time = between(0.01, 0.1)

    @task
    def send_event(self):
        self.client.post(
            "/api/v1/events",
            json={"event_type": "order.paid", "payload": {"amount": 42}, "idempotency_key": str(uuid.uuid4())},
            headers={"X-API-Key": os.environ["API_KEY"]},
        )
