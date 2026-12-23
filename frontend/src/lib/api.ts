import type {
  AffinityProfile,
  Channel,
  DailyDigest,
  FeedItem,
  ItemListResponse,
  LLMTestResult,
  PushLog,
  PushPreview,
  PushRule,
  RuntimeSettings,
  SemanticSearchHit,
  Source,
  SyncResult,
  SyncStatus,
  SystemStats,
  UserAction,
  WeeklyMarkdown,
} from "./types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore non-json error
    }
    throw new Error(detail);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  getStats: () => request<SystemStats>("/api/v1/stats"),

  listChannels: () => request<Channel[]>("/api/v1/channels"),
  createChannel: (payload: {
    slug: string;
    name: string;
    description: string;
    color: string;
    icon: string;
    mode_group: string;
  }) =>
    request<Channel>("/api/v1/channels", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteChannel: (channelId: string) =>
    request<void>(`/api/v1/channels/${channelId}`, { method: "DELETE" }),

  listSources: (channelSlug?: string) =>
    request<Source[]>(
      `/api/v1/sources${channelSlug ? `?channel_slug=${encodeURIComponent(channelSlug)}` : ""}`
    ),
  createSource: (payload: {
    channel_id: string;
    name: string;
    adapter_type: string;
    config: Record<string, unknown>;
    poll_interval_sec?: number;
    weight?: number;
  }) =>
    request<Source>("/api/v1/sources", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateSource: (sourceId: string, payload: Partial<Source>) =>
    request<Source>(`/api/v1/sources/${sourceId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteSource: (sourceId: string) =>
    request<void>(`/api/v1/sources/${sourceId}`, { method: "DELETE" }),
  syncAllSources: () => request<SyncResult>("/api/v1/sources/sync", { method: "POST" }),
  getSyncStatus: () => request<SyncStatus>("/api/v1/sources/sync/status"),
  syncSingleSource: (sourceId: string) =>
    request<SyncResult>(`/api/v1/sources/${sourceId}/sync`, { method: "POST" }),

  listItems: (params: {
    channel_slug?: string;
    mode_group?: "focus" | "leisure";
    min_score?: number;
    bookmarked_only?: boolean;
    unread_only?: boolean;
    q?: string;
    sort?: "signal" | "latest" | "personalized";
    limit?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params.channel_slug) qs.set("channel_slug", params.channel_slug);
    if (params.mode_group) qs.set("mode_group", params.mode_group);
    if (params.min_score && params.min_score > 0) qs.set("min_score", String(params.min_score));
    if (params.bookmarked_only) qs.set("bookmarked_only", "true");
    if (params.unread_only) qs.set("unread_only", "true");
    if (params.q) qs.set("q", params.q);
    if (params.sort) qs.set("sort", params.sort);
    if (params.limit) qs.set("limit", String(params.limit));
    return request<ItemListResponse>(`/api/v1/items?${qs.toString()}`);
  },
  getItem: (itemId: string) => request<FeedItem>(`/api/v1/items/${itemId}`),
  getRelatedItems: (itemId: string) =>
    request<SemanticSearchHit[]>(`/api/v1/items/${itemId}/related`),
  reweaveItem: (itemId: string) =>
    request<FeedItem>(`/api/v1/items/${itemId}/reweave`, { method: "POST" }),
  reweaveRecent: (limit = 8) =>
    request<{ updated_count: number }>(`/api/v1/items/reweave-recent?limit=${limit}`, {
      method: "POST",
    }),
  markAllRead: (channelSlug?: string) =>
    request<{ updated_count: number }>(
      `/api/v1/items/mark-all-read${channelSlug ? `?channel_slug=${encodeURIComponent(channelSlug)}` : ""}`,
      { method: "POST" }
    ),
  updateItemAction: (itemId: string, payload: Partial<UserAction>) =>
    request<UserAction>(`/api/v1/items/${itemId}/action`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  getTodayDigest: (refresh = false) =>
    request<DailyDigest>(`/api/v1/digest/today${refresh ? "?refresh=true" : ""}`),

  listPushRules: () => request<PushRule[]>("/api/v1/push-rules"),
  createPushRule: (payload: {
    name: string;
    notifier_type: string;
    notifier_config: Record<string, unknown>;
    trigger_type: string;
    schedule_time: string;
    channel_slugs: string[];
    min_signal_score: number;
    max_items: number;
  }) =>
    request<PushRule>("/api/v1/push-rules", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updatePushRule: (ruleId: string, payload: Partial<PushRule>) =>
    request<PushRule>(`/api/v1/push-rules/${ruleId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deletePushRule: (ruleId: string) =>
    request<void>(`/api/v1/push-rules/${ruleId}`, { method: "DELETE" }),
  previewPushRule: (ruleId: string) =>
    request<PushPreview>(`/api/v1/push-rules/${ruleId}/preview`),
  testPushRule: (ruleId: string, dryRun = false) =>
    request<PushLog>(`/api/v1/push-rules/${ruleId}/test?dry_run=${dryRun ? "true" : "false"}`, {
      method: "POST",
    }),
  recentPushLogs: () => request<PushLog[]>("/api/v1/push-rules/logs/recent"),

  getSettings: () => request<RuntimeSettings>("/api/v1/settings"),
  updateSettings: (payload: Record<string, unknown>) =>
    request<RuntimeSettings>("/api/v1/settings", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  testLLM: () => request<LLMTestResult>("/api/v1/settings/test-llm", { method: "POST" }),

  getAffinityProfile: () => request<AffinityProfile>("/api/v1/insights/profile"),
  semanticSearch: (q: string, limit = 10) =>
    request<SemanticSearchHit[]>(
      `/api/v1/insights/search?q=${encodeURIComponent(q)}&limit=${limit}`
    ),
  getWeeklyMarkdown: (days = 7) =>
    request<WeeklyMarkdown>(`/api/v1/insights/weekly-markdown?days=${days}`),
};
