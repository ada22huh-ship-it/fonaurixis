
import logging
from datetime import datetime, timezone

from worker.worker import celery_app

logger = logging.getLogger("fonaurixis.tasks")


@celery_app.task(
    name="worker.tasks.health_check",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def health_check(self):
    """
    Confirms that the background worker can execute tasks.
    This task does not connect to brokers or place trades.
    """
    try:
        return {
            "status": "ok",
            "service": "fonaurixis-worker",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        logger.exception("Worker health check failed.")
        raise self.retry(exc=exc)


@celery_app.task(name="worker.tasks.system_status")
def system_status():
    """
    Returns basic background-worker status.
    No account credentials or trading actions are accessed.
    """
    return {
        "status": "running",
        "service": "fonaurixis-worker",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "live_trading_enabled": False,
    }
