from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters import adapter_registry
from app.database import get_db
from app.models import Channel, Item, Source
from app.schemas import SourceCreate, SourceOut, SourceUpdate, SyncResultOut, SyncStatusOut
from app.services.digest import digest_service
from app.services.ingestion import ingestion_service

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/adapters")
async def list_adapters() -> list[dict[str, str]]:
    return adapter_registry.describe_all()


@router.get("", response_model=list[SourceOut])
async def list_sources(
    channel_slug: str | None = None, db: AsyncSession = Depends(get_db)
) -> list[SourceOut]:
    stmt = (
        select(Source, Channel)
        .join(Channel, Channel.id == Source.channel_id)
        .order_by(Channel.sort_order.asc(), Source.name.asc())
    )
    if channel_slug:
        stmt = stmt.where(Channel.slug == channel_slug)

    rows = (await db.execute(stmt)).all()
    item_counts = dict(
        (await db.execute(select(Item.source_id, func.count(Item.id)).group_by(Item.source_id))).all()
    )

    return [
        SourceOut(
            id=src.id,
            channel_id=src.channel_id,
            channel_name=ch.name,
            channel_slug=ch.slug,
            channel_color=ch.color,
            name=src.name,
            adapter_type=src.adapter_type,
            config=src.config,
            poll_interval_sec=src.poll_interval_sec,
            weight=src.weight,
            enabled=src.enabled,
            health_status=src.health_status,
            consecutive_failures=src.consecutive_failures,
            last_fetched_at=src.last_fetched_at,
            last_success_at=src.last_success_at,
            avg_latency_ms=src.avg_latency_ms,
            last_error=src.last_error,
            item_count=int(item_counts.get(src.id, 0)),
        )
        for src, ch in rows
    ]


@router.post("", response_model=SourceOut, status_code=status.HTTP_201_CREATED)
async def create_source(payload: SourceCreate, db: AsyncSession = Depends(get_db)) -> SourceOut:
    if payload.adapter_type not in adapter_registry.list_types():
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported adapter_type '{payload.adapter_type}'. Available: {adapter_registry.list_types()}",
        )
    ch = (await db.execute(select(Channel).where(Channel.id == payload.channel_id))).scalar_one_or_none()
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")

    src = Source(**payload.model_dump())
    db.add(src)
    await db.commit()
    await db.refresh(src)

    return SourceOut(
        id=src.id,
        channel_id=src.channel_id,
        channel_name=ch.name,
        channel_slug=ch.slug,
        channel_color=ch.color,
        name=src.name,
        adapter_type=src.adapter_type,
        config=src.config,
        poll_interval_sec=src.poll_interval_sec,
        weight=src.weight,
        enabled=src.enabled,
        health_status=src.health_status,
        consecutive_failures=src.consecutive_failures,
        last_fetched_at=src.last_fetched_at,
        last_success_at=src.last_success_at,
        avg_latency_ms=src.avg_latency_ms,
        last_error=src.last_error,
        item_count=0,
    )


@router.patch("/{source_id}", response_model=SourceOut)
async def update_source(
    source_id: str, payload: SourceUpdate, db: AsyncSession = Depends(get_db)
) -> SourceOut:
    src = (await db.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(src, k, v)
    await db.commit()
    await db.refresh(src)
    ch = (await db.execute(select(Channel).where(Channel.id == src.channel_id))).scalar_one()

    return SourceOut(
        id=src.id,
        channel_id=src.channel_id,
        channel_name=ch.name,
        channel_slug=ch.slug,
        channel_color=ch.color,
        name=src.name,
        adapter_type=src.adapter_type,
        config=src.config,
        poll_interval_sec=src.poll_interval_sec,
        weight=src.weight,
        enabled=src.enabled,
        health_status=src.health_status,
        consecutive_failures=src.consecutive_failures,
        last_fetched_at=src.last_fetched_at,
        last_success_at=src.last_success_at,
        avg_latency_ms=src.avg_latency_ms,
        last_error=src.last_error,
    )


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(source_id: str, db: AsyncSession = Depends(get_db)) -> None:
    src = (await db.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")
    await db.delete(src)
    await db.commit()


@router.get("/sync/status", response_model=SyncStatusOut)
async def get_sync_status() -> SyncStatusOut:
    return SyncStatusOut(**ingestion_service.get_sync_status())


@router.post("/sync", response_model=SyncResultOut)
async def sync_all_sources(db: AsyncSession = Depends(get_db)) -> SyncResultOut:
    summary = await ingestion_service.sync_all_enabled(force=True)
    if summary["new_items"] > 0:
        await digest_service.get_or_generate_today(db, force_refresh=True)
    return SyncResultOut(**summary)


@router.post("/{source_id}/sync", response_model=SyncResultOut)
async def sync_single_source(source_id: str, db: AsyncSession = Depends(get_db)) -> SyncResultOut:
    try:
        out = await ingestion_service.sync_source(db, source_id, force=True)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if out["new_items"] > 0:
        await digest_service.get_or_generate_today(db, force_refresh=True)
    return SyncResultOut(
        sources_processed=1,
        new_items=out["new_items"],
        skipped_items=out["skipped_items"],
        errors=[out["error"]] if out["error"] else [],
    )
