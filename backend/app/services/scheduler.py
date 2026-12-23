from datetime import datetime
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.config import settings
from app.database import async_session_factory
from app.models import PushRule
from app.services.digest import digest_service
from app.services.ingestion import ingestion_service
from app.services.push import push_service

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def _scheduled_sync_job() -> None:
    logger.info("Running scheduled Loom source sync...")
    summary = await ingestion_service.sync_all_enabled(force=False)
    logger.info(
        "Scheduled sync complete: sources=%d new=%d skipped=%d errors=%d",
        summary["sources_processed"],
        summary["new_items"],
        summary["skipped_items"],
        len(summary["errors"]),
    )
    if summary["new_items"] > 0:
        async with async_session_factory() as db:
            await digest_service.get_or_generate_today(db, force_refresh=True)


async def _scheduled_push_tick() -> None:
    now_local = datetime.now()
    now_hhmm = now_local.strftime("%H:%M")
    today_str = now_local.strftime("%Y-%m-%d")
    async with async_session_factory() as db:
        res = await db.execute(
            select(PushRule).where(
                PushRule.enabled.is_(True),
                PushRule.trigger_type == "daily_digest",
                PushRule.schedule_time == now_hhmm,
            )
        )
        rules = list(res.scalars().all())
        for rule in rules:
            if rule.last_triggered_at and rule.last_triggered_at.strftime("%Y-%m-%d") == today_str:
                continue
            await push_service.execute_rule(db, rule, dry_run=False)


def start_scheduler() -> None:
    if not settings.scheduler_enabled or scheduler.running:
        return
    scheduler.add_job(
        _scheduled_sync_job,
        "interval",
        minutes=25,
        id="loom_periodic_sync",
        replace_existing=True,
    )
    scheduler.add_job(
        _scheduled_push_tick,
        "interval",
        minutes=1,
        id="loom_push_tick",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Loom APScheduler started")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Loom APScheduler stopped")
