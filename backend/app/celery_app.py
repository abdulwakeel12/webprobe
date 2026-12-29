
import os

from celery import Celery
from dotenv import load_dotenv


load_dotenv()


celery_app = Celery(
    "webprobe",
    broker=os.environ["CELERY_BROKER_URL"],
    include=["backend.app.tasks"],
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    timezone="UTC",
    enable_utc=True,
)
