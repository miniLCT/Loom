import asyncio
from datetime import datetime, timedelta, timezone
import logging
import re
import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters import adapter_registry
from app.adapters.extractor import extract_article_text
from app.config import settings
from app.database import async_session_factory
from app.models import Channel, Enrichment, Item, Source, UserAction
from app.services.push import push_service
from app.weave import weave_engine

logger = logging.getLogger(__name__)


def _build_cluster_key(title: str) -> str:
    """Simple deterministic topic key for grouping near-duplicate headlines across sources."""
    tokens = re.findall(r"[a-z0-9]{4,}|[\u4e00-\u9fff]{2,}", title.lower())
    stop = {"with", "from", "that", "this", "into", "over", "after", "about", "more", "what", "will", "have"}
    significant = [t for t in tokens if t not in stop][:5]
    return "-".join(sorted(set(significant)))[:120] if significant else ""


class IngestionService:
    """Resilient async ingestion & AI weaving pipeline with circuit-breaker health tracking and live status."""

    def __init__(self) -> None:
        self._sync_status: dict = {
            "running": False,
            "total": 0,
            "completed": 0,
            "current_source": "",
            "new_items": 0,
            "skipped_items": 0,
            "errors_count": 0,
            "last_finished_at": None,
        }

    def get_sync_status(self) -> dict:
        return dict(self._sync_status)

    async def sync_source(self, db: AsyncSession, source_id: str, *, force: bool = False) -> dict:
        result = await db.execute(select(Source).where(Source.id == source_id))
        source = result.scalar_one_or_none()
        if not source:
            raise ValueError(f"Source {source_id} not found")

        if not force and not source.enabled:
            return {"new_items": 0, "skipped_items": 0, "error": None}

        # Circuit breaker check
        if (
            not force
            and source.health_status == "circuit_open"
            and source.last_fetched_at
            and (datetime.now(timezone.utc) - source.last_fetched_at) < timedelta(minutes=30)
        ):
            return {"new_items": 0, "skipped_items": 0, "error": "circuit_open_cooldown"}

        channel_res = await db.execute(select(Channel).where(Channel.id == source.channel_id))
        channel = channel_res.scalar_one()

        adapter = adapter_registry.get(source.adapter_type)
        started = time.perf_counter()
        source.last_fetched_at = datetime.now(timezone.utc)

        try:
            fetch_resp = await adapter.fetch(
                source.config,
                etag=None if force else source.etag,
                last_modified=None if force else source.last_modified,
                timeout=settings.fetch_timeout_seconds,
            )
            elapsed_ms = int((time.perf_counter() - started) * 1000)
            source.avg_latency_ms = (
                elapsed_ms
                if source.avg_latency_ms == 0
                else int(source.avg_latency_ms * 0.7 + elapsed_ms * 0.3)
            )
            source.consecutive_failures = 0
            source.health_status = "healthy"
            source.last_success_at = datetime.now(timezone.utc)
            source.last_error = None
            if fetch_resp.etag:
                source.etag = fetch_resp.etag
            if fetch_resp.last_modified:
                source.last_modified = fetch_resp.last_modified

            if fetch_resp.not_modified:
                await db.commit()
                return {"new_items": 0, "skipped_items": 0, "error": None}

            new_count = 0
            skipped_count = 0
            extracted_in_source = 0

            for raw in fetch_resp.items:
                canonical = raw.canonical_url
                content_hash = raw.content_hash
                existing = await db.execute(
                    select(Item.id).where(
                        (Item.canonical_url == canonical) | (Item.content_hash == content_hash)
                    )
                )
                if existing.scalar_one_or_none():
                    skipped_count += 1
                    continue

                content_body = raw.content or ""
                # Smart full-text extraction for short RSS/HN summaries (bounded per sync for speed)
                if (
                    len(content_body) < 200
                    and source.adapter_type in {"rss", "hackernews"}
                    and extracted_in_source < 4
                ):
                    extracted = await extract_article_text(canonical, timeout=5)
                    if len(extracted) > len(content_body):
                        content_body = extracted
                        extracted_in_source += 1

                item = Item(
                    source_id=source.id,
                    channel_id=channel.id,
                    external_id=raw.external_id[:250],
                    canonical_url=canonical[:1000],
                    title=raw.title[:500],
                    raw_content=content_body,
                    author=raw.author[:150],
                    published_at=raw.published_at,
                    fetched_at=datetime.now(timezone.utc),
                    content_hash=content_hash,
                    cluster_key=_build_cluster_key(raw.title),
                    extra_meta=raw.extra_meta,
                    weave_status="pending",
                )
                db.add(item)
                await db.flush()

                woven = await weave_engine.weave_item(
                    title=item.title,
                    content=item.raw_content,
                    channel_slug=channel.slug,
                    channel_name=channel.name,
                    source_name=source.name,
                    source_weight=source.weight,
                    extra_meta=item.extra_meta,
                )
                enrichment = Enrichment(
                    item_id=item.id,
                    title_zh=woven.title_zh,
                    tldr=woven.tldr,
                    key_points=woven.key_points,
                    cross_domain_insight=woven.cross_domain_insight,
                    signal_score=woven.signal_score,
                    tags=woven.tags,
                    sentiment=woven.sentiment,
                    reading_minutes=woven.reading_minutes,
                    llm_model=woven.llm_model,
                )
                item.weave_status = "done" if woven.used_llm else "fallback"
                db.add(enrichment)
                db.add(UserAction(item_id=item.id))
                await db.flush()
                if enrichment.signal_score >= 80:
                    await push_service.dispatch_realtime_alerts(
                        db, item=item, enrichment=enrichment, channel=channel, source=source
                    )
                new_count += 1

            await db.commit()
            return {"new_items": new_count, "skipped_items": skipped_count, "error": None}

        except Exception as exc:
            source.consecutive_failures += 1
            source.last_error = str(exc)[:500]
            source.health_status = "circuit_open" if source.consecutive_failures >= 3 else "degraded"
            await db.commit()
            logger.warning("Source sync failed [%s]: %s", source.name, exc)
            return {"new_items": 0, "skipped_items": 0, "error": f"{source.name}: {exc}"}

    async def reweave_item(self, db: AsyncSession, item_id: str) -> Item:
        row = (
            await db.execute(
                select(Item, Source, Channel, Enrichment)
                .join(Source, Source.id == Item.source_id)
                .join(Channel, Channel.id == Item.channel_id)
                .outerjoin(Enrichment, Enrichment.item_id == Item.id)
                .where(Item.id == item_id)
            )
        ).one_or_none()
        if not row:
            raise ValueError(f"Item {item_id} not found")

        item, source, channel, enrichment = row
        if len(item.raw_content or "") < 300:
            extracted = await extract_article_text(item.canonical_url, timeout=8)
            if len(extracted) > len(item.raw_content or ""):
                item.raw_content = extracted

        woven = await weave_engine.weave_item(
            title=item.title,
            content=item.raw_content,
            channel_slug=channel.slug,
            channel_name=channel.name,
            source_name=source.name,
            source_weight=source.weight,
            extra_meta=item.extra_meta or {},
        )
        if not enrichment:
            enrichment = Enrichment(item_id=item.id)
            db.add(enrichment)

        enrichment.title_zh = woven.title_zh
        enrichment.tldr = woven.tldr
        enrichment.key_points = woven.key_points
        enrichment.cross_domain_insight = woven.cross_domain_insight
        enrichment.signal_score = woven.signal_score
        enrichment.tags = woven.tags
        enrichment.sentiment = woven.sentiment
        enrichment.reading_minutes = woven.reading_minutes
        enrichment.llm_model = woven.llm_model
        enrichment.processed_at = datetime.now(timezone.utc)
        item.weave_status = "done" if woven.used_llm else "fallback"

        await db.commit()
        return item

    async def reweave_recent(self, db: AsyncSession, limit: int = 8) -> int:
        res = await db.execute(select(Item.id).order_by(Item.published_at.desc()).limit(limit))
        ids = list(res.scalars().all())
        count = 0
        for iid in ids:
            await self.reweave_item(db, iid)
            count += 1
        return count

    async def sync_all_enabled(self, *, force: bool = False) -> dict:
        async with async_session_factory() as db:
            res = await db.execute(select(Source.id, Source.name).where(Source.enabled.is_(True)))
            targets = list(res.all())

        self._sync_status = {
            "running": True,
            "total": len(targets),
            "completed": 0,
            "current_source": targets[0][1] if targets else "",
            "new_items": 0,
            "skipped_items": 0,
            "errors_count": 0,
            "last_finished_at": self._sync_status.get("last_finished_at"),
        }

        sem = asyncio.Semaphore(settings.fetch_concurrency)
        total_new = 0
        total_skipped = 0
        errors: list[str] = []

        async def _run_one(sid: str, sname: str) -> None:
            nonlocal total_new, total_skipped
            async with sem:
                self._sync_status["current_source"] = sname
                async with async_session_factory() as session:
                    out = await self.sync_source(session, sid, force=force)
                    total_new += out["new_items"]
                    total_skipped += out["skipped_items"]
                    if out["error"] and out["error"] != "circuit_open_cooldown":
                        errors.append(out["error"])
                self._sync_status["completed"] += 1
                self._sync_status["new_items"] = total_new
                self._sync_status["skipped_items"] = total_skipped
                self._sync_status["errors_count"] = len(errors)

        try:
            await asyncio.gather(*(_run_one(sid, sname) for sid, sname in targets))
        finally:
            self._sync_status["running"] = False
            self._sync_status["current_source"] = ""
            self._sync_status["last_finished_at"] = datetime.now(timezone.utc)

        return {
            "sources_processed": len(targets),
            "new_items": total_new,
            "skipped_items": total_skipped,
            "errors": errors,
        }


ingestion_service = IngestionService()
