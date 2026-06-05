from celery import Celery
from app.core.config import settings
import os

celery_app = Celery(
    "pkos_worker",
    broker=getattr(settings, "REDIS_URL", "redis://localhost:6379/0"),
    backend=getattr(settings, "REDIS_URL", "redis://localhost:6379/0"),
    include=['app.services.document_processing']
)

# If running in tests, configure Celery to execute tasks synchronously
# without needing a real broker
if os.environ.get("TESTING") == "1":
    celery_app.conf.update(
        task_always_eager=True,
        task_eager_propagates=True,
    )
else:
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
    )
