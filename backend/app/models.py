import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Channel(Base):
    """User interest channel (e.g. AI & Reasoning, Tech, Finance, Crypto, Gaming, Skiing)."""

    __tablename__ = "channels"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    color: Mapped[str] = mapped_column(String(24), default="#818CF8", nullable=False)
    icon: Mapped[str] = mapped_column(String(48), default="sparkles", nullable=False)
    mode_group: Mapped[str] = mapped_column(String(32), default="focus", nullable=False)  # focus | leisure
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    sources: Mapped[list["Source"]] = relationship(
        "Source", back_populates="channel", cascade="all, delete-orphan"
    )


class Source(Base):
    """A single pluggable data source ('Thread') attached to a Channel."""

    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    channel_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("channels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    adapter_type: Mapped[str] = mapped_column(String(48), nullable=False)  # rss, arxiv, hackernews, huggingface, defillama
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    poll_interval_sec: Mapped[int] = mapped_column(Integer, default=1800, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # High-availability health & circuit breaker state
    health_status: Mapped[str] = mapped_column(String(24), default="idle", nullable=False)  # idle | healthy | degraded | circuit_open
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    avg_latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    etag: Mapped[str | None] = mapped_column(String(256), nullable=True)
    last_modified: Mapped[str | None] = mapped_column(String(256), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    channel: Mapped["Channel"] = relationship("Channel", back_populates="sources")
    items: Mapped[list["Item"]] = relationship(
        "Item", back_populates="source", cascade="all, delete-orphan"
    )


class Item(Base):
    """Normalized ingested content item."""

    __tablename__ = "items"
    __table_args__ = (
        UniqueConstraint("canonical_url", name="uq_items_canonical_url"),
        Index("ix_items_published_at", "published_at"),
        Index("ix_items_content_hash", "content_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    channel_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("channels.id", ondelete="CASCADE"), index=True, nullable=False
    )
    external_id: Mapped[str] = mapped_column(String(256), default="", nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    raw_content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    author: Mapped[str] = mapped_column(String(160), default="", nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    cluster_key: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    extra_meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    weave_status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)  # pending | done | fallback | failed

    source: Mapped["Source"] = relationship("Source", back_populates="items")
    enrichment: Mapped["Enrichment | None"] = relationship(
        "Enrichment", back_populates="item", uselist=False, cascade="all, delete-orphan"
    )
    user_action: Mapped["UserAction | None"] = relationship(
        "UserAction", back_populates="item", uselist=False, cascade="all, delete-orphan"
    )


class Enrichment(Base):
    """AI-woven intelligence attached to an Item."""

    __tablename__ = "enrichments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("items.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    title_zh: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    tldr: Mapped[str] = mapped_column(Text, default="", nullable=False)
    key_points: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    cross_domain_insight: Mapped[str] = mapped_column(Text, default="", nullable=False)
    signal_score: Mapped[int] = mapped_column(Integer, default=65, index=True, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(24), default="neutral", nullable=False)  # bullish | neutral | cautious | breakthrough
    reading_minutes: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    llm_model: Mapped[str] = mapped_column(String(80), default="heuristic-v1", nullable=False)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    item: Mapped["Item"] = relationship("Item", back_populates="enrichment")


class UserAction(Base):
    """Personal reading state, bookmark, interest vote, and Markdown learning note."""

    __tablename__ = "user_actions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("items.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_bookmarked: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    interest_vote: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # -1 | 0 | 1
    personal_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    item: Mapped["Item"] = relationship("Item", back_populates="user_action")


class DailyDigest(Base):
    """Daily AI-woven Tapestry brief across channels."""

    __tablename__ = "daily_digests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    date_key: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)  # YYYY-MM-DD
    headline: Mapped[str] = mapped_column(String(256), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    highlights: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    cross_domain_thread: Mapped[str] = mapped_column(Text, default="", nullable=False)
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    llm_model: Mapped[str] = mapped_column(String(80), default="heuristic-v1", nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class PushRule(Base):
    """Configurable push rule for Telegram / Feishu / Webhook notifications."""

    __tablename__ = "push_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    notifier_type: Mapped[str] = mapped_column(String(32), nullable=False)  # telegram | feishu | webhook
    notifier_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    trigger_type: Mapped[str] = mapped_column(String(32), default="daily_digest", nullable=False)  # realtime | daily_digest
    schedule_time: Mapped[str] = mapped_column(String(16), default="08:30", nullable=False)  # HH:MM
    channel_slugs: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)  # empty = all channels
    min_signal_score: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    max_items: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_triggered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    logs: Mapped[list["PushLog"]] = relationship(
        "PushLog", back_populates="rule", cascade="all, delete-orphan"
    )


class PushLog(Base):
    """Delivery audit log for push notifications."""

    __tablename__ = "push_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("push_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False)  # sent | dry_run | failed
    items_sent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    preview_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    rule: Mapped["PushRule"] = relationship("PushRule", back_populates="logs")


class PushDelivery(Base):
    """Deduplication ledger so realtime alerts never send the same item twice per rule."""

    __tablename__ = "push_deliveries"
    __table_args__ = (UniqueConstraint("rule_id", "item_id", name="uq_push_delivery_rule_item"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("push_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
    item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("items.id", ondelete="CASCADE"), index=True, nullable=False
    )
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AppSetting(Base):
    """Runtime key-value configuration persisted in DB (overrides .env without restart)."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
