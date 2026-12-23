from datetime import datetime, timezone
import logging
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Enrichment, Item, PushDelivery, PushLog, PushRule, Source
from app.notifiers import notifier_registry
from app.notifiers.base import DigestCardItem, PushMessage
from app.services.runtime_settings import runtime_settings_service

logger = logging.getLogger(__name__)


class PushService:
    def _merge_notifier_config(self, notifier_type: str, rule_cfg: dict[str, Any]) -> dict[str, Any]:
        rt = runtime_settings_service.get_cached()
        merged = dict(rule_cfg or {})
        if notifier_type == "feishu" and not merged.get("webhook_url"):
            merged["webhook_url"] = rt.get("feishu_webhook_url", "")
        elif notifier_type == "telegram":
            if not merged.get("bot_token"):
                merged["bot_token"] = rt.get("telegram_bot_token", "")
            if not merged.get("chat_id"):
                merged["chat_id"] = rt.get("telegram_chat_id", "")
        elif notifier_type == "email":
            merged.setdefault("smtp_host", rt.get("smtp_host", ""))
            merged.setdefault("smtp_port", rt.get("smtp_port", 465))
            merged.setdefault("smtp_user", rt.get("smtp_user", ""))
            merged.setdefault("smtp_password", rt.get("smtp_password", ""))
            if not merged.get("to_email"):
                merged["to_email"] = rt.get("smtp_to") or rt.get("smtp_user", "")
        return merged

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
        cfg = self._merge_notifier_config(rule.notifier_type, rule.notifier_config)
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
            "payload_preview": notifier.build_payload(msg, cfg),
        }

    async def execute_rule(
        self, db: AsyncSession, rule: PushRule, *, dry_run: bool = False
    ) -> PushLog:
        items = await self._select_items_for_rule(db, rule)
        notifier = notifier_registry.get(rule.notifier_type)
        cfg = self._merge_notifier_config(rule.notifier_type, rule.notifier_config)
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
            ok, err = await notifier.send(msg, cfg)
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

    async def dispatch_realtime_alerts(
        self,
        db: AsyncSession,
        *,
        item: Item,
        enrichment: Enrichment,
        channel: Channel,
        source: Source,
    ) -> int:
        """Immediately push newly ingested high-signal item to matching realtime rules (deduped)."""
        rules = (
            await db.execute(
                select(PushRule).where(
                    PushRule.enabled.is_(True),
                    PushRule.trigger_type == "realtime",
                    PushRule.min_signal_score <= enrichment.signal_score,
                )
            )
        ).scalars().all()

        sent_count = 0
        for rule in rules:
            if rule.channel_slugs and channel.slug not in rule.channel_slugs:
                continue

            already = (
                await db.execute(
                    select(PushDelivery.id).where(
                        PushDelivery.rule_id == rule.id, PushDelivery.item_id == item.id
                    )
                )
            ).scalar_one_or_none()
            if already:
                continue

            notifier = notifier_registry.get(rule.notifier_type)
            cfg = self._merge_notifier_config(rule.notifier_type, rule.notifier_config)
            card = DigestCardItem(
                title=enrichment.title_zh or item.title,
                tldr=enrichment.tldr,
                url=item.canonical_url,
                channel_name=channel.name,
                source_name=source.name,
                signal_score=enrichment.signal_score,
                cross_domain_insight=enrichment.cross_domain_insight,
            )
            msg = PushMessage(
                title=f"⚡ 突发高分信号 · {channel.name} ({enrichment.signal_score})",
                subtitle=f"触发规则：{rule.name}",
                items=[card],
            )
            ok, err = await notifier.send(msg, cfg)
            if ok:
                db.add(PushDelivery(rule_id=rule.id, item_id=item.id))
                db.add(
                    PushLog(
                        rule_id=rule.id,
                        status="sent",
                        items_sent=1,
                        preview_text=notifier.render_markdown(msg),
                    )
                )
                rule.last_triggered_at = datetime.now(timezone.utc)
                sent_count += 1
            else:
                logger.debug("Realtime alert skipped/failed for rule %s: %s", rule.name, err)
        return sent_count


push_service = PushService()
