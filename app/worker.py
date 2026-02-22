"""
ARQ Background Worker for NuxBill.
Handles scheduled tasks (expiration checks, etc.)
Run with: arq app.worker.WorkerSettings
"""

import os
import logging
from urllib.parse import urlparse
from arq import cron
from arq.connections import RedisSettings
from app.services.tasks import TaskService
from app.database import engine

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nuxbill.worker")


def _parse_redis_url(url: str) -> RedisSettings:
    """Parse REDIS_URL into RedisSettings."""
    parsed = urlparse(url)
    return RedisSettings(
        host=parsed.hostname or "localhost",
        port=parsed.port or 6379,
        password=parsed.password or None,
        database=int(parsed.path.lstrip("/") or 0),
    )


# Load Redis settings from environment
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
redis_settings = _parse_redis_url(REDIS_URL)


async def startup(ctx):
    logger.info("Worker starting up...")
    logger.info(f"Connected to Redis: {redis_settings.host}:{redis_settings.port}")


async def shutdown(ctx):
    logger.info("Worker shutting down...")
    await engine.dispose()


class WorkerSettings:
    """
    ARQ Worker Settings.
    Run with: arq app.worker.WorkerSettings
    """

    functions = [TaskService.check_expired_users]

    # Run every 5 minutes
    cron_jobs = [
        cron(
            TaskService.check_expired_users,
            minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55},
        )
    ]

    on_startup = startup
    on_shutdown = shutdown

    redis_settings = redis_settings
