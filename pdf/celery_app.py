import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Setup Celery
# If Redis is not available, we can fallback to the SQLite database as broker for simple dev
broker_url = os.getenv("CELERY_BROKER_URL", REDIS_URL)

celery_app = Celery(
    "documind_tasks",
    broker=broker_url,
    backend=broker_url
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Fail fast if broker (Redis) is unreachable so the HTTP request never blocks
    broker_transport_options={
        "socket_connect_timeout": 2,
        "socket_timeout": 2,
    },
    broker_connection_retry_on_startup=False,
)
