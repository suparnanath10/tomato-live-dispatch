
from celery import Celery
from app.config import REDIS_URL

if not REDIS_URL:
    raise RuntimeError("REDIS_URL is not configured in .env")


celery_app = Celery(
    "tomato_live",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks"],
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    broker_use_ssl={"ssl_cert_reqs": "required"},
    redis_backend_use_ssl={"ssl_cert_reqs": "required"},
)
