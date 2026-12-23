"use client";

import { useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Plus,
  RefreshCw,
  Trash2,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Channel, Source } from "@/lib/types";
import { formatRelativeTime } from "@/lib/utils";

interface SourcesStudioProps {
  sources: Source[];
  channels: Channel[];
  onRefresh: () => Promise<void>;
}

export function SourcesStudio({ sources, channels, onRefresh }: SourcesStudioProps) {
  const [syncingId, setSyncingId] = useState<string | null>(null);
  const [syncingAll, setSyncingAll] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);

  // New source form state
  const [channelId, setChannelId] = useState(channels[0]?.id || "");
  const [name, setName] = useState("");
  const [adapterType, setAdapterType] = useState("rss");
  const [urlOrQuery, setUrlOrQuery] = useState("");
  const [creating, setCreating] = useState(false);

  const showNotice = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4000);
  };

  const handleSyncSingle = async (src: Source) => {
    setSyncingId(src.id);
    try {
      const res = await api.syncSingleSource(src.id);
      await onRefresh();
      if (res.errors.length > 0) {
        showNotice(`同步告警：${res.errors[0]}`);
      } else {
        showNotice(`「${src.name}」同步完成：新增 ${res.new_items} 条，跳过重复 ${res.skipped_items} 条`);
      }
    } catch (err) {
      showNotice(`同步失败：${(err as Error).message}`);
    } finally {
      setSyncingId(null);
    }
  };

  const handleSyncAll = async () => {
    setSyncingAll(true);
    try {
      const res = await api.syncAllSources();
      await onRefresh();
      showNotice(
        `全量织网完成：扫描 ${res.sources_processed} 个源，新增 ${res.new_items} 条高信噪比情报` +
          (res.errors.length ? `（${res.errors.length} 个源暂不可达）` : "")
      );
    } catch (err) {
      showNotice(`同步失败：${(err as Error).message}`);
    } finally {
      setSyncingAll(false);
    }
  };

  const handleToggleEnabled = async (src: Source) => {
    await api.updateSource(src.id, { enabled: !src.enabled });
    await onRefresh();
  };

  const handleDelete = async (src: Source) => {
    await api.deleteSource(src.id);
    await onRefresh();
    showNotice(`已移除数据源「${src.name}」`);
  };

  const SOURCE_TEMPLATES = [
    { label: "GitHub Python AI", name: "GitHub Python Trending", adapter: "github_trending", val: "python" },
    { label: "华尔街见闻快讯", name: "华尔街见闻 · A股与宏观", adapter: "wallstreetcn", val: "a-stock-channel" },
    { label: "少数派", name: "少数派 Sspai", adapter: "rss", val: "https://sspai.com/feed" },
    { label: "Reddit 滑雪", name: "Reddit r/skiing", adapter: "rss", val: "https://www.reddit.com/r/skiing/.rss" },
    { label: "Reddit 游戏", name: "Reddit r/games", adapter: "rss", val: "https://www.reddit.com/r/games/.rss" },
  ];

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !(channelId || channels[0]?.id)) return;
    setCreating(true);
    try {
      let config: Record<string, unknown> = { limit: 10 };
      if (adapterType === "rss") {
        config = { url: urlOrQuery.trim(), limit: 10 };
      } else if (adapterType === "arxiv") {
        config = { query: urlOrQuery.trim() || "cat:cs.AI", max_results: 10 };
      } else if (adapterType === "hackernews") {
        config = { min_score: Number(urlOrQuery) || 120, limit: 15 };
      } else if (adapterType === "github_trending") {
        config = { language: urlOrQuery.trim(), since: "daily", limit: 10 };
      } else if (adapterType === "wallstreetcn") {
        config = { channel: urlOrQuery.trim() || "global-channel", min_importance: 1, limit: 10 };
      } else if (adapterType === "defillama") {
        config = { min_tvl_usd: 50000000, min_abs_change_1d: 6, limit: 8 };
      }
      await api.createSource({
        channel_id: channelId || channels[0].id,
        name: name.trim(),
        adapter_type: adapterType,
        config,
      });
      setName("");
      setUrlOrQuery("");
      setShowAdd(false);
      await onRefresh();
      showNotice(`新丝线数据源「${name.trim()}」已接入 Loom`);
    } catch (err) {
      showNotice(`创建失败：${(err as Error).message}`);
    } finally {
      setCreating(false);
    }
  };

  const healthyCount = sources.filter(
    (s) => s.health_status === "healthy" || s.health_status === "idle"
  ).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-[20px] font-semibold tracking-tight text-[var(--loom-text)]">
            丝线数据源管理 · Threads Studio
          </h1>
          <p className="text-[13px] text-[var(--loom-text-muted)] mt-0.5">
            插件化适配器架构，内置单源熔断保护与延迟监测。随时接入 RSS、arXiv、HN、链上接口或任意新兴趣源。
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleSyncAll}
            disabled={syncingAll}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] hover:bg-[var(--loom-surface-hover)] text-[12.5px] font-medium text-[var(--loom-text)] transition-colors cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncingAll ? "animate-spin" : ""}`} />
            {syncingAll ? "全量抓取中..." : "立即全量同步"}
          </button>
          <button
            onClick={() => {
              setChannelId(channels[0]?.id || "");
              setShowAdd(true);
            }}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[12.5px] font-medium transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            添加数据源
          </button>
        </div>
      </div>

      {toast && (
        <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-4 py-2.5 text-[13px] text-indigo-300">
          {toast}
        </div>
      )}

      {/* Health Summary Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-4">
          <p className="text-[11.5px] text-[var(--loom-text-muted)]">已接入丝线源</p>
          <p className="font-mono-num text-[24px] font-semibold text-[var(--loom-text)] mt-1">
            {sources.length}
          </p>
        </div>
        <div className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-4">
          <p className="text-[11.5px] text-[var(--loom-text-muted)]">健康运行</p>
          <p className="font-mono-num text-[24px] font-semibold text-emerald-400 mt-1">
            {healthyCount}
          </p>
        </div>
        <div className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-4">
          <p className="text-[11.5px] text-[var(--loom-text-muted)]">降级 / 熔断</p>
          <p className="font-mono-num text-[24px] font-semibold text-amber-400 mt-1">
            {sources.length - healthyCount}
          </p>
        </div>
      </div>

      {/* Sources Table */}
      <div className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] overflow-hidden">
        <div className="divide-y divide-[var(--loom-border)]">
          {sources.map((src) => {
            const isHealthy = src.health_status === "healthy" || src.health_status === "idle";
            return (
              <div
                key={src.id}
                className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-[var(--loom-surface-hover)]/60 transition-colors"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    {isHealthy ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                    )}
                    <span className="text-[14px] font-medium text-[var(--loom-text)]">
                      {src.name}
                    </span>
                    <span className="font-mono-num text-[10.5px] uppercase px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] text-[var(--loom-text-secondary)]">
                      {src.adapter_type}
                    </span>
                    <span className="inline-flex items-center gap-1 text-[11px] text-[var(--loom-text-secondary)]">
                      <span
                        className="w-1.5 h-1.5 rounded-full"
                        style={{ backgroundColor: src.channel_color }}
                      />
                      {src.channel_name}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 text-[11.5px] text-[var(--loom-text-muted)] font-mono-num flex-wrap">
                    <span>已入库 {src.item_count} 条</span>
                    <span>·</span>
                    <span>延迟 {src.avg_latency_ms}ms</span>
                    <span>·</span>
                    <span>上次同步：{formatRelativeTime(src.last_fetched_at)}</span>
                    {src.last_error && (
                      <span className="text-amber-400 truncate max-w-md">
                        · 错误：{src.last_error}
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => handleSyncSingle(src)}
                    disabled={syncingId === src.id}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[var(--loom-border)] text-[12px] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] hover:border-[var(--loom-border-strong)] transition-colors cursor-pointer disabled:opacity-50"
                  >
                    <Activity
                      className={`w-3.5 h-3.5 ${syncingId === src.id ? "animate-pulse text-indigo-400" : ""}`}
                    />
                    {syncingId === src.id ? "抓取中" : "同步"}
                  </button>
                  <button
                    onClick={() => handleToggleEnabled(src)}
                    className={`px-2.5 py-1.5 rounded-lg text-[12px] border transition-colors cursor-pointer ${
                      src.enabled
                        ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/25"
                        : "bg-zinc-500/10 text-zinc-400 border-zinc-500/20"
                    }`}
                  >
                    {src.enabled ? "已启用" : "已暂停"}
                  </button>
                  <button
                    onClick={() => handleDelete(src)}
                    title="删除数据源"
                    className="p-1.5 rounded-lg text-[var(--loom-text-muted)] hover:text-rose-400 hover:bg-rose-500/10 transition-colors cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Add Source Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={() => setShowAdd(false)} />
          <form
            onSubmit={handleCreate}
            className="relative z-10 w-full max-w-lg rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-[16px] font-semibold text-[var(--loom-text)]">接入新的丝线数据源</h2>
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="p-1 rounded-lg text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-1.5">
              <p className="text-[11px] text-[var(--loom-text-muted)]">快捷数据源模板（点击一键填入）：</p>
              <div className="flex flex-wrap gap-1.5">
                {SOURCE_TEMPLATES.map((tpl) => (
                  <button
                    key={tpl.label}
                    type="button"
                    onClick={() => {
                      setName(tpl.name);
                      setAdapterType(tpl.adapter);
                      setUrlOrQuery(tpl.val);
                    }}
                    className="px-2 py-1 rounded-lg border border-[var(--loom-border)] bg-[var(--loom-elevated)] hover:border-indigo-500/40 text-[11.5px] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
                  >
                    + {tpl.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                  归属频道
                </label>
                <select
                  value={channelId}
                  onChange={(e) => setChannelId(e.target.value)}
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
                >
                  {channels.map((ch) => (
                    <option key={ch.id} value={ch.id}>
                      {ch.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                  适配器插件
                </label>
                <select
                  value={adapterType}
                  onChange={(e) => setAdapterType(e.target.value)}
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
                >
                  <option value="rss">RSS / Atom / RSSHub</option>
                  <option value="github_trending">GitHub Trending 开源趋势</option>
                  <option value="wallstreetcn">华尔街见闻 7×24 快讯</option>
                  <option value="arxiv">arXiv 学术论文 API</option>
                  <option value="hackernews">Hacker News API</option>
                  <option value="huggingface">Hugging Face Daily Papers</option>
                  <option value="defillama">DeFiLlama TVL 异动</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                数据源名称
              </label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="例如：Powder 滑雪杂志 / 机核游戏 / Anthropic Blog"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
              />
            </div>

            {(adapterType === "rss" ||
              adapterType === "arxiv" ||
              adapterType === "hackernews" ||
              adapterType === "github_trending" ||
              adapterType === "wallstreetcn") && (
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                  {adapterType === "rss"
                    ? "RSS / RSSHub 订阅地址"
                    : adapterType === "arxiv"
                      ? "arXiv 检索表达式"
                      : adapterType === "github_trending"
                        ? "编程语言过滤（留空抓全榜，如 python / rust）"
                        : adapterType === "wallstreetcn"
                          ? "频道代码（global-channel / us-stock-channel / tech-channel / blockchain-channel）"
                          : "最低 HN 分数阈值"}
                </label>
                <input
                  required={adapterType === "rss"}
                  value={urlOrQuery}
                  onChange={(e) => setUrlOrQuery(e.target.value)}
                  placeholder={
                    adapterType === "rss"
                      ? "https://example.com/feed.xml"
                      : adapterType === "arxiv"
                        ? "cat:cs.AI AND reasoning"
                        : adapterType === "github_trending"
                          ? "python"
                          : adapterType === "wallstreetcn"
                            ? "global-channel"
                            : "120"
                  }
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] font-mono-num text-[var(--loom-text)]"
                />
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="px-4 py-2 rounded-xl border border-[var(--loom-border)] text-[13px] text-[var(--loom-text-secondary)] cursor-pointer"
              >
                取消
              </button>
              <button
                type="submit"
                disabled={creating}
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[13px] font-medium cursor-pointer disabled:opacity-50"
              >
                {creating ? "接入中..." : "确认接入"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
