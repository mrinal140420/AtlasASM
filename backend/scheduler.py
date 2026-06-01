"""
APScheduler setup for AtlasASM.

Uses AsyncIOScheduler (APScheduler 3.x) to schedule recurring background
tasks such as daily change detection.
"""

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from tasks.change_detector import run_daily_diff

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def start_scheduler() -> None:
    """Register scheduled jobs and start the scheduler.

    Jobs:
    - ``daily_diff``: Runs the change detector every day at 03:00 UTC.
    """
    scheduler.add_job(
        run_daily_diff,
        trigger="cron",
        hour=3,
        minute=0,
        id="daily_diff",
        name="Daily Change Detection",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("APScheduler started — daily_diff scheduled at 03:00 UTC")


def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler shut down")
