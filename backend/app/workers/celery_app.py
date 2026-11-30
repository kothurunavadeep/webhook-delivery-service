from celery import Celery

from app.core.config import settings

celery_app = Celery("relay", broker=settings.redis_url, include=["app.workers.tasks"])
celery_app.conf.update(
    task_acks_late=True,                 # re-deliver if a worker dies mid-task
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    # Retries use countdown up to 2h, so the visibility timeout must be longer than that.
    broker_transport_options={"visibility_timeout": 4 * 3600},
    beat_schedule={"requeue-stuck-deliveries": {"task": "requeue_stuck", "schedule": 60.0}},
)
