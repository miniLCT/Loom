from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters import adapter_registry
from app.config import settings
from app.database import get_db
from app.models import Channel, Enrichment, Item, Source, UserAction
from app.notifiers import notifier_registry
from app.schemas import SystemStatsOut
from app.services.runtime_settings import runtime_settings_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=SystemStatsOut)
async def get_system_stats(db: AsyncSession = Depends(get_db)) -> SystemStatsOut:
    total_items = int((await db.execute(select(func.count(Item.id)))).scalar() or 0)
    unread_items = int(
        (
            await db.execute(
                select(func.count(Item.id))
                .outerjoin(UserAction, UserAction.item_id == Item.id)
                .where((UserAction.is_read.is_(False)) | (UserAction.id.is_(None)))
            )
        ).scalar()
        or 0
    )
    bookmarked_items = int(
        (
            await db.execute(
                select(func.count(UserAction.id)).where(UserAction.is_bookmarked.is_(True))
            )
        ).scalar()
        or 0
    )
    high_signal_items = int(
        (
            await db.execute(
                select(func.count(Enrichment.id)).where(Enrichment.signal_score >= 80)
            )
        ).scalar()
        or 0
    )
    total_channels = int((await db.execute(select(func.count(Channel.id)))).scalar() or 0)
    total_sources = int((await db.execute(select(func.count(Source.id)))).scalar() or 0)
    healthy_sources = int(
        (
            await db.execute(
                select(func.count(Source.id)).where(Source.health_status.in_(["healthy", "idle"]))
            )
        ).scalar()
        or 0
    )
    degraded_sources = total_sources - healthy_sources

    rt = await runtime_settings_service.load(db)
    llm_on = bool(str(rt.get("llm_api_key") or "").strip())
    llm_model_name = str(rt.get("llm_model") or "gpt-4o-mini")

    return SystemStatsOut(
        total_items=total_items,
        unread_items=unread_items,
        bookmarked_items=bookmarked_items,
        high_signal_items=high_signal_items,
        total_channels=total_channels,
        total_sources=total_sources,
        healthy_sources=healthy_sources,
        degraded_sources=degraded_sources,
        llm_enabled=llm_on,
        llm_model=llm_model_name if llm_on else "heuristic-v1 (Fallback)",
        available_adapters=adapter_registry.list_types(),
        available_notifiers=notifier_registry.list_types(),
    )
