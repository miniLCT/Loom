from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, DailyDigest, Enrichment, Item
from app.weave import weave_engine


class DigestService:
    async def get_or_generate_today(
        self, db: AsyncSession, *, force_refresh: bool = False
    ) -> DailyDigest:
        date_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        existing_res = await db.execute(
            select(DailyDigest).where(DailyDigest.date_key == date_key)
        )
        existing = existing_res.scalar_one_or_none()
        if existing and not force_refresh:
            return existing

        # Query top high-signal items across channels
        stmt = (
            select(Item, Enrichment, Channel)
            .join(Enrichment, Enrichment.item_id == Item.id)
            .join(Channel, Channel.id == Item.channel_id)
            .order_by(desc(Enrichment.signal_score), desc(Item.published_at))
            .limit(12)
        )
        rows = (await db.execute(stmt)).all()

        # Diversify across channels so the morning Tapestry stays balanced
        picked: list[dict] = []
        seen_per_channel: dict[str, int] = {}
        for item, enrichment, channel in rows:
            count = seen_per_channel.get(channel.slug, 0)
            if count >= 2 and len(picked) < 5:
                continue
            seen_per_channel[channel.slug] = count + 1
            picked.append(
                {
                    "id": item.id,
                    "title": item.title,
                    "title_zh": enrichment.title_zh,
                    "tldr": enrichment.tldr,
                    "signal_score": enrichment.signal_score,
                    "channel_slug": channel.slug,
                    "channel_name": channel.name,
                    "channel_color": channel.color,
                }
            )
            if len(picked) >= 6:
                break

        synthesized = await weave_engine.synthesize_daily_digest(date_key, picked)

        if existing:
            existing.headline = synthesized["headline"]
            existing.executive_summary = synthesized["executive_summary"]
            existing.highlights = synthesized["highlights"]
            existing.cross_domain_thread = synthesized["cross_domain_thread"]
            existing.item_count = len(picked)
            existing.llm_model = synthesized["llm_model"]
            existing.generated_at = datetime.now(timezone.utc)
            await db.commit()
            await db.refresh(existing)
            return existing

        digest = DailyDigest(
            date_key=date_key,
            headline=synthesized["headline"],
            executive_summary=synthesized["executive_summary"],
            highlights=synthesized["highlights"],
            cross_domain_thread=synthesized["cross_domain_thread"],
            item_count=len(picked),
            llm_model=synthesized["llm_model"],
        )
        db.add(digest)
        await db.commit()
        await db.refresh(digest)
        return digest


digest_service = DigestService()
