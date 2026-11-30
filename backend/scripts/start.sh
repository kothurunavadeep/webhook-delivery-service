#!/bin/sh
set -e
alembic upgrade head
# Free hosting tiers have no background-worker service, so optionally run worker + beat in-process.
if [ "$RUN_WORKER_IN_PROCESS" = "true" ]; then
  celery -A app.workers.celery_app worker -B --loglevel=info --concurrency=2 &
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
