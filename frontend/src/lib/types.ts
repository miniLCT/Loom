export interface Channel {
  id: string;
  slug: string;
  name: string;
  description: string;
  color: string;
  icon: string;
  mode_group: "focus" | "leisure" | string;
  sort_order: number;
  is_active: boolean;
  source_count: number;
  unread_count: number;
  total_items: number;
}

export interface Source {
  id: string;
  channel_id: string;
  channel_name: string;
  channel_slug: string;
  channel_color: string;
  name: string;
  adapter_type: string;
  config: Record<string, unknown>;
  poll_interval_sec: number;
  weight: number;
  enabled: boolean;
  health_status: "idle" | "healthy" | "degraded" | "circuit_open" | string;
  consecutive_failures: number;
  last_fetched_at: string | null;
  last_success_at: string | null;
  avg_latency_ms: number;
  last_error: string | null;
  item_count: number;
}

export interface Enrichment {
  title_zh: string;
  tldr: string;
  key_points: string[];
  cross_domain_insight: string;
  signal_score: number;
  tags: string[];
  sentiment: "breakthrough" | "bullish" | "neutral" | "cautious" | string;
  reading_minutes: number;
  llm_model: string;
}

export interface UserAction {
  is_read: boolean;
  is_bookmarked: boolean;
  interest_vote: number;
  personal_note: string;
}

export interface FeedItem {
  id: string;
  source_id: string;
  source_name: string;
  adapter_type: string;
  channel_id: string;
  channel_slug: string;
  channel_name: string;
  channel_color: string;
  canonical_url: string;
  title: string;
  raw_content: string;
  author: string;
  published_at: string;
  fetched_at: string;
  weave_status: string;
  extra_meta: Record<string, unknown>;
  cluster_count: number;
  enrichment: Enrichment | null;
  user_action: UserAction;
}

export interface ItemListResponse {
  items: FeedItem[];
  total: number;
  has_more: boolean;
}

export interface DigestHighlight {
  channel_slug: string;
  channel_name: string;
  channel_color: string;
  title: string;
  summary: string;
  signal_score: number;
  item_id: string | null;
}

export interface DailyDigest {
  date_key: string;
  headline: string;
  executive_summary: string;
  highlights: DigestHighlight[];
  cross_domain_thread: string;
  item_count: number;
  llm_model: string;
  generated_at: string;
}

export interface PushRule {
  id: string;
  name: string;
  notifier_type: "telegram" | "feishu" | "email" | "webhook";
  notifier_config: Record<string, unknown>;
  trigger_type: "realtime" | "daily_digest";
  schedule_time: string;
  channel_slugs: string[];
  min_signal_score: number;
  max_items: number;
  enabled: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

export interface PushPreview {
  rule_id: string;
  notifier_type: string;
  item_count: number;
  title: string;
  markdown_body: string;
  payload_preview: Record<string, unknown>;
}

export interface PushLog {
  id: string;
  rule_id: string;
  status: "sent" | "dry_run" | "failed" | string;
  items_sent: number;
  preview_text: string;
  error_message: string | null;
  sent_at: string;
}

export interface SystemStats {
  total_items: number;
  unread_items: number;
  bookmarked_items: number;
  high_signal_items: number;
  total_channels: number;
  total_sources: number;
  healthy_sources: number;
  degraded_sources: number;
  llm_enabled: boolean;
  llm_model: string;
  available_adapters: string[];
  available_notifiers: string[];
}

export interface SyncResult {
  sources_processed: number;
  new_items: number;
  skipped_items: number;
  errors: string[];
}

export interface SyncStatus {
  running: boolean;
  total: number;
  completed: number;
  current_source: string;
  new_items: number;
  skipped_items: number;
  errors_count: number;
  last_finished_at: string | null;
}

export interface RuntimeSettings {
  llm_base_url: string;
  llm_api_key_masked: string;
  llm_enabled: boolean;
  llm_model: string;
  custom_focus_prompt: string;
  telegram_bot_token_masked: string;
  telegram_chat_id: string;
  feishu_webhook_url: string;
  smtp_host: string;
  smtp_port: number;
  smtp_user: string;
  smtp_password_masked: string;
  smtp_to: string;
}

export interface LLMTestResult {
  ok: boolean;
  model: string;
  latency_ms: number;
  message: string;
}

export interface AffinityProfile {
  interactions: {
    reads: number;
    bookmarks: number;
    notes: number;
    upvotes: number;
    downvotes: number;
  };
  top_tags: { tag: string; weight: number; count: number }[];
  muted_tags: { tag: string; weight: number; count: number }[];
  top_sources: { source_name: string; weight: number }[];
  channel_affinity: {
    slug: string;
    name: string;
    color: string;
    score: number;
    interactions: number;
  }[];
  prompt_context: string;
}

export interface SemanticSearchHit {
  similarity: number;
  item: FeedItem;
}

export interface WeeklyMarkdown {
  filename: string;
  period_days: number;
  bookmarked_count: number;
  high_signal_count: number;
  markdown: string;
}
