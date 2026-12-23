from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


# ---------- Channel ----------
class ChannelCreate(BaseModel):
    slug: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")
    name: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    color: str = "#818CF8"
    icon: str = "sparkles"
    mode_group: str = "focus"  # focus | leisure
    sort_order: int = 10


class ChannelUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    color: str | None = None
    icon: str | None = None
    mode_group: str | None = None
    sort_order: int | None = None
    is_active: bool | None = None


class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    color: str
    icon: str
    mode_group: str
    sort_order: int
    is_active: bool
    source_count: int = 0
    unread_count: int = 0
    total_items: int = 0


# ---------- Source ----------
class SourceCreate(BaseModel):
    channel_id: str
    name: str = Field(..., min_length=1, max_length=160)
    adapter_type: str = Field(..., min_length=2, max_length=48)
    config: dict[str, Any] = Field(default_factory=dict)
    poll_interval_sec: int = Field(default=1800, ge=300, le=86400)
    weight: float = Field(default=1.0, ge=0.1, le=3.0)
    enabled: bool = True


class SourceUpdate(BaseModel):
    channel_id: str | None = None
    name: str | None = None
    config: dict[str, Any] | None = None
    poll_interval_sec: int | None = Field(default=None, ge=300, le=86400)
    weight: float | None = Field(default=None, ge=0.1, le=3.0)
    enabled: bool | None = None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel_id: str
    channel_name: str = ""
    channel_slug: str = ""
    channel_color: str = "#818CF8"
    name: str
    adapter_type: str
    config: dict[str, Any]
    poll_interval_sec: int
    weight: float
    enabled: bool
    health_status: str
    consecutive_failures: int
    last_fetched_at: datetime | None
    last_success_at: datetime | None
    avg_latency_ms: int
    last_error: str | None
    item_count: int = 0


class SyncResultOut(BaseModel):
    sources_processed: int
    new_items: int
    skipped_items: int
    errors: list[str] = Field(default_factory=list)


class SyncStatusOut(BaseModel):
    running: bool
    total: int
    completed: int
    current_source: str
    new_items: int
    skipped_items: int
    errors_count: int
    last_finished_at: datetime | None = None


class MarkAllReadOut(BaseModel):
    updated_count: int


# ---------- Item & Enrichment ----------
class EnrichmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title_zh: str
    tldr: str
    key_points: list[str]
    cross_domain_insight: str
    signal_score: int
    tags: list[str]
    sentiment: str
    reading_minutes: int
    llm_model: str


class UserActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    is_read: bool = False
    is_bookmarked: bool = False
    interest_vote: int = 0
    personal_note: str = ""


class UserActionUpdate(BaseModel):
    is_read: bool | None = None
    is_bookmarked: bool | None = None
    interest_vote: int | None = Field(default=None, ge=-1, le=1)
    personal_note: str | None = None


class ItemOut(BaseModel):
    id: str
    source_id: str
    source_name: str
    adapter_type: str
    channel_id: str
    channel_slug: str
    channel_name: str
    channel_color: str
    canonical_url: str
    title: str
    raw_content: str
    author: str
    published_at: datetime
    fetched_at: datetime
    weave_status: str
    extra_meta: dict[str, Any]
    cluster_count: int = 1
    enrichment: EnrichmentOut | None = None
    user_action: UserActionOut


class ItemListOut(BaseModel):
    items: list[ItemOut]
    total: int
    has_more: bool


# ---------- Digest ----------
class DigestHighlightOut(BaseModel):
    channel_slug: str
    channel_name: str
    channel_color: str
    title: str
    summary: str
    signal_score: int
    item_id: str | None = None


class DailyDigestOut(BaseModel):
    date_key: str
    headline: str
    executive_summary: str
    highlights: list[DigestHighlightOut]
    cross_domain_thread: str
    item_count: int
    llm_model: str
    generated_at: datetime


# ---------- Push Rules ----------
class PushRuleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=140)
    notifier_type: str = Field(..., pattern=r"^(telegram|feishu|email|webhook)$")
    notifier_config: dict[str, Any] = Field(default_factory=dict)
    trigger_type: str = Field(default="daily_digest", pattern=r"^(realtime|daily_digest)$")
    schedule_time: str = Field(default="08:30", pattern=r"^\d{2}:\d{2}$")
    channel_slugs: list[str] = Field(default_factory=list)
    min_signal_score: int = Field(default=78, ge=0, le=100)
    max_items: int = Field(default=6, ge=1, le=20)
    enabled: bool = True


class PushRuleUpdate(BaseModel):
    name: str | None = None
    notifier_config: dict[str, Any] | None = None
    trigger_type: str | None = None
    schedule_time: str | None = None
    channel_slugs: list[str] | None = None
    min_signal_score: int | None = Field(default=None, ge=0, le=100)
    max_items: int | None = Field(default=None, ge=1, le=20)
    enabled: bool | None = None


class PushRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    notifier_type: str
    notifier_config: dict[str, Any]
    trigger_type: str
    schedule_time: str
    channel_slugs: list[str]
    min_signal_score: int
    max_items: int
    enabled: bool
    last_triggered_at: datetime | None
    created_at: datetime


class PushLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    status: str
    items_sent: int
    preview_text: str
    error_message: str | None
    sent_at: datetime


class PushPreviewOut(BaseModel):
    rule_id: str
    notifier_type: str
    item_count: int
    title: str
    markdown_body: str
    payload_preview: dict[str, Any]


# ---------- System Stats ----------
class SystemStatsOut(BaseModel):
    total_items: int
    unread_items: int
    bookmarked_items: int
    high_signal_items: int
    total_channels: int
    total_sources: int
    healthy_sources: int
    degraded_sources: int
    llm_enabled: bool
    llm_model: str
    available_adapters: list[str]
    available_notifiers: list[str]


class RuntimeSettingsOut(BaseModel):
    llm_base_url: str
    llm_api_key_masked: str
    llm_enabled: bool
    llm_model: str
    custom_focus_prompt: str
    telegram_bot_token_masked: str
    telegram_chat_id: str
    feishu_webhook_url: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password_masked: str
    smtp_to: str


class RuntimeSettingsUpdate(BaseModel):
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str | None = None
    custom_focus_prompt: str | None = None
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    feishu_webhook_url: str | None = None
    smtp_host: str | None = None
    smtp_port: int | None = None
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_to: str | None = None


class LLMTestOut(BaseModel):
    ok: bool
    model: str
    latency_ms: int
    message: str


class TagAffinityOut(BaseModel):
    tag: str
    weight: float
    count: int


class SourceAffinityOut(BaseModel):
    source_name: str
    weight: float


class ChannelAffinityOut(BaseModel):
    slug: str
    name: str
    color: str
    score: float
    interactions: int


class AffinityProfileOut(BaseModel):
    interactions: dict[str, int]
    top_tags: list[TagAffinityOut]
    muted_tags: list[TagAffinityOut]
    top_sources: list[SourceAffinityOut]
    channel_affinity: list[ChannelAffinityOut]
    prompt_context: str


class SemanticSearchHitOut(BaseModel):
    similarity: float
    item: ItemOut


class WeeklyMarkdownOut(BaseModel):
    filename: str
    period_days: int
    bookmarked_count: int
    high_signal_count: int
    markdown: str
