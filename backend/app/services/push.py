from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Enrichment, Item, PushLog, PushRule, Source
from app.notifiers import notifier_registry
from app.notifiers.base import DigestCardItem, PushMessage


class PushService:
    async def _select_items_for_rule(self, db: AsyncSession, rule: PushRule) -> list[DigestCardItem]:
        stmt = (
            select(Item, Enrichment, Channel, Source)
            .join(Enrichment, Enrichment.item_id == Item.id)
            .join(Channel, Channel.id == Item.channel_id)
            .join(Source, Source.id == Item.source_id)
            .where(Enrichment.signal_score >= rule.min_signal_score)
            .order_by(desc(Enrichment.signal_score), desc(Item.published_at))
            .limit(rule.max_items)
        )
        if rule.channel_slugs:
            stmt = stmt.where(Channel.slug.in_(rule.channel_slugs))

        rows = (await db.execute(stmt)).all()
        return [
            DigestCardItem(
                title=enrichment.title_zh or item.title,
                tldr=enrichment.tldr,
                url=item.canonical_url,
                channel_name=channel.name,
                source_name=source.name,
                signal_score=enrichment.signal_score,
                cross_domain_insight=enrichment.cross_domain_insight,
            )
            for item, enrichment, channel, source in rows
        ]

    async def build_preview(self, db: AsyncSession, rule: PushRule) -> dict:
        items = await self._select_items_for_rule(db, rule)
        notifier = notifier_registry.get(rule.notifier_type)
        now_label = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        msg = PushMessage(
            title=f"{rule.name} ({now_label})",
            subtitle=f"精选 {len(items)} 条高信噪比情报 · 阈值 ≥ {rule.min_signal_score}",
            items=items,
        )
        return {
            "rule_id": rule.id,
            "notifier_type": rule.notifier_type,
            "item_count": len(items),
            "title": msg.title,
            "markdown_body": notifier.render_markdown(msg),
            "payload_preview": notifier.build_payload(msg, rule.notifier_config),
        }

    async def execute_rule(
        self, db: AsyncSession, rule: PushRule, *, dry_run: bool = False
    ) -> PushLog:
        items = await self._select_items_for_rule(db, rule)
        notifier = notifier_registry.get(rule.notifier_type)
        now_label = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        msg = PushMessage(
            title=f"{rule.name} ({now_label})",
            subtitle=f"精选 {len(items)} 条高信噪比情报 · 阈值 ≥ {rule.min_signal_score}",
            items=items,
        )
        markdown_preview = notifier.render_markdown(msg)

        if dry_run:
            log = PushLog(
                rule_id=rule.id,
                status="dry_run",
                items_sent=len(items),
                preview_text=markdown_preview,
                error_message=None,
            )
        else:
            ok, err = await notifier.send(msg, rule.notifier_config)
            log = PushLog(
                rule_id=rule.id,
                status="sent" if ok else "failed",
                items_sent=len(items) if ok else 0,
                preview_text=markdown_preview,
                error_message=err,
            )
            rule.last_triggered_at = datetime.now(timezone.utc)

        db.add(log)
        await db.commit()
        await db.refresh(log)
        return log


push_service = PushService()
