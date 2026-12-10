
import os
import logging

from celery import Celery
from celery.signals import worker_ready, worker_shutdown

logger = logging.getLogger("fonaurixis.worker")
logging.basicConfig(level=logging.INFO)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "fonaurixis_megalodon",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "worker.tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    broker_connection_retry_on_startup=True,
    result_expires=3600,
)

@worker_ready.connect
def on_worker_ready(sender=None, **kwargs):
    logger.info("FONAURIXIS MEGALODON background worker started.")

@worker_shutdown.connect
def on_worker_shutdown(sender=None, **kwargs):
    logger.info("FONAURIXIS MEGALODON background worker stopped.")
