"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlignJustify,
  LayoutGrid,
  Moon,
  RefreshCw,
  Search,
  SlidersHorizontal,
  Sun,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Channel, DailyDigest, FeedItem, Source, SystemStats } from "@/lib/types";
import { CommandPalette } from "./CommandPalette";
import { CreateChannelModal } from "./CreateChannelModal";
import { DigestBanner } from "./DigestBanner";
import { ItemCard } from "./ItemCard";
import { PushStudio } from "./PushStudio";
import { ReadingDrawer } from "./ReadingDrawer";
import { type NavView, Sidebar } from "./Sidebar";
import { SourcesStudio } from "./SourcesStudio";

export function LoomApp() {
  const [activeView, setActiveView] = useState<NavView>({ type: "tapestry" });
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [density, setDensity] = useState<"editorial" | "compact">("editorial");
  const [sortMode, setSortMode] = useState<"signal" | "latest">("signal");
  const [minScore, setMinScore] = useState<number>(0);

  const [channels, setChannels] = useState<Channel[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [items, setItems] = useState<FeedItem[]>([]);
  const [digest, setDigest] = useState<DailyDigest | null>(null);
  const [stats, setStats] = useState<SystemStats | null>(null);

  const [selectedItem, setSelectedItem] = useState<FeedItem | null>(null);
  const [loadingFeed, setLoadingFeed] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [refreshingDigest, setRefreshingDigest] = useState(false);
  const [syncBanner, setSyncBanner] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const [showCreateChannel, setShowCreateChannel] = useState(false);
  const [showPalette, setShowPalette] = useState(false);

  // Sync HTML dark class
  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [theme]);

  // Cmd+K shortcut
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setShowPalette((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const loadMeta = useCallback(async () => {
    try {
      const [ch, src, st] = await Promise.all([
        api.listChannels(),
        api.listSources(),
        api.getStats(),
      ]);
      setChannels(ch);
      setSources(src);
      setStats(st);
      setApiError(null);
    } catch (err) {
      setApiError(`无法连接 Loom 后端 API (${(err as Error).message})，请确认 FastAPI 服务正在 8000 端口运行。`);
    }
  }, []);

  const loadDigest = useCallback(async (forceRefresh = false) => {
    setRefreshingDigest(true);
    try {
      const d = await api.getTodayDigest(forceRefresh);
      setDigest(d);
    } catch {
      // ignore if backend down
    } finally {
      setRefreshingDigest(false);
    }
  }, []);

  const loadFeed = useCallback(async () => {
    if (activeView.type === "sources" || activeView.type === "push") return;
    setLoadingFeed(true);
    try {
      const res = await api.listItems({
        channel_slug: activeView.type === "channel" ? activeView.slug : undefined,
        min_score: activeView.type === "high_signal" ? Math.max(80, minScore) : minScore,
        bookmarked_only: activeView.type === "library",
        sort: sortMode,
        limit: 50,
      });
      setItems(res.items);
      setApiError(null);
    } catch (err) {
      setApiError((err as Error).message);
    } finally {
      setLoadingFeed(false);
    }
  }, [activeView, minScore, sortMode]);

  useEffect(() => {
    loadMeta();
    loadDigest(false);
  }, [loadMeta, loadDigest]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const handleSyncNow = async () => {
    setSyncing(true);
    try {
      const res = await api.syncAllSources();
      await Promise.all([loadMeta(), loadFeed(), loadDigest(true)]);
      setSyncBanner(
        `织网同步完成：扫描 ${res.sources_processed} 个丝线源，新编织 ${res.new_items} 条情报` +
          (res.errors.length ? `（${res.errors.length} 个外部源暂超时）` : "")
      );
      setTimeout(() => setSyncBanner(null), 5000);
    } catch (err) {
      setSyncBanner(`同步异常：${(err as Error).message}`);
    } finally {
      setSyncing(false);
    }
  };

  const handleUpdateAction = async (
    itemId: string,
    patch: {
      is_read?: boolean;
      is_bookmarked?: boolean;
      interest_vote?: number;
      personal_note?: string;
    }
  ) => {
    const updated = await api.updateItemAction(itemId, patch);
    setItems((prev) =>
      prev.map((it) => (it.id === itemId ? { ...it, user_action: updated } : it))
    );
    setSelectedItem((prev) =>
      prev && prev.id === itemId ? { ...prev, user_action: updated } : prev
    );
    loadMeta();
  };

  const handleOpenItem = (item: FeedItem) => {
    setSelectedItem(item);
    if (!item.user_action.is_read) {
      handleUpdateAction(item.id, { is_read: true });
    }
  };

  const handleSelectItemById = async (itemId: string) => {
    const found = items.find((i) => i.id === itemId);
    if (found) {
      handleOpenItem(found);
      return;
    }
    try {
      const fetched = await api.getItem(itemId);
      handleOpenItem(fetched);
    } catch {
      // ignore
    }
  };

  const activeChannel =
    activeView.type === "channel" ? channels.find((c) => c.slug === activeView.slug) : null;

  const headerTitle =
    activeView.type === "tapestry"
      ? "今日织锦 · Tapestry"
      : activeView.type === "high_signal"
        ? "高分 Alpha 精选"
        : activeView.type === "library"
          ? "个人收藏与学习笔记"
          : activeView.type === "channel"
            ? activeChannel?.name || activeView.slug
            : activeView.type === "sources"
              ? "丝线数据源"
              : "推送编排";

  const isFeedView = activeView.type !== "sources" && activeView.type !== "push";

  return (
    <div className="min-h-screen flex bg-[var(--loom-bg)] text-[var(--loom-text)]">
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        channels={channels}
        stats={stats}
        onOpenCreateChannel={() => setShowCreateChannel(true)}
      />

      <main className="flex-1 min-w-0 flex flex-col">
        {/* Top Sticky Bar */}
        <header className="sticky top-0 z-20 h-14 px-6 border-b border-[var(--loom-border)] bg-[var(--loom-bg)]/80 backdrop-blur-xl flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <h1 className="text-[15px] font-semibold tracking-tight text-[var(--loom-text)] truncate">
              {headerTitle}
            </h1>
            {activeChannel?.description && (
              <span className="hidden md:inline text-[12px] text-[var(--loom-text-muted)] truncate">
                — {activeChannel.description}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => setShowPalette(true)}
              className="hidden sm:inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border border-[var(--loom-border)] bg-[var(--loom-surface)] hover:border-[var(--loom-border-strong)] text-[12px] text-[var(--loom-text-muted)] transition-colors cursor-pointer"
            >
              <Search className="w-3.5 h-3.5" />
              <span>全局搜索...</span>
              <kbd className="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)]">
                ⌘K
              </kbd>
            </button>

            <button
              onClick={handleSyncNow}
              disabled={syncing}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[12px] font-medium transition-colors cursor-pointer disabled:opacity-60"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${syncing ? "animate-spin" : ""}`} />
              {syncing ? "编织中..." : "立即织网"}
            </button>

            <button
              onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
              title="切换暗黑 / 暖纸浅色主题"
              className="p-2 rounded-xl border border-[var(--loom-border)] bg-[var(--loom-surface)] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
          </div>
        </header>

        {/* Main Workspace Container */}
        <div className="flex-1 w-full max-w-5xl mx-auto px-5 sm:px-8 py-6 space-y-5">
          {apiError && (
            <div className="rounded-xl border border-rose-500/35 bg-rose-500/10 px-4 py-3 text-[13px] text-rose-300">
              {apiError}
            </div>
          )}

          {syncBanner && (
            <div className="rounded-xl border border-indigo-500/35 bg-indigo-500/10 px-4 py-2.5 text-[13px] text-indigo-300">
              {syncBanner}
            </div>
          )}

          {activeView.type === "sources" ? (
            <SourcesStudio
              sources={sources}
              channels={channels}
              onRefresh={async () => {
                await Promise.all([loadMeta(), loadFeed(), loadDigest(false)]);
              }}
            />
          ) : activeView.type === "push" ? (
            <PushStudio channels={channels} />
          ) : (
            <>
              {/* Hero Morning Digest on Tapestry View */}
              {activeView.type === "tapestry" && (
                <DigestBanner
                  digest={digest}
                  loading={refreshingDigest}
                  onRefresh={() => loadDigest(true)}
                  onSelectItemById={handleSelectItemById}
                />
              )}

              {/* Feed Filter Controls */}
              {isFeedView && (
                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => setSortMode("signal")}
                      className={`px-3 py-1.5 rounded-lg text-[12px] font-medium transition-colors cursor-pointer ${
                        sortMode === "signal"
                          ? "bg-[var(--loom-surface)] text-[var(--loom-text)] border border-[var(--loom-border-strong)]"
                          : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                      }`}
                    >
                      按信噪比排序
                    </button>
                    <button
                      onClick={() => setSortMode("latest")}
                      className={`px-3 py-1.5 rounded-lg text-[12px] font-medium transition-colors cursor-pointer ${
                        sortMode === "latest"
                          ? "bg-[var(--loom-surface)] text-[var(--loom-text)] border border-[var(--loom-border-strong)]"
                          : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                      }`}
                    >
                      按最新时间
                    </button>
                  </div>

                  <div className="flex items-center gap-2.5">
                    <div className="flex items-center gap-1.5 text-[12px] text-[var(--loom-text-muted)]">
                      <SlidersHorizontal className="w-3.5 h-3.5" />
                      <span>阈值</span>
                      <select
                        value={minScore}
                        onChange={(e) => setMinScore(Number(e.target.value))}
                        className="rounded-lg border border-[var(--loom-border)] bg-[var(--loom-surface)] px-2 py-1 text-[12px] font-mono-num text-[var(--loom-text)]"
                      >
                        <option value={0}>全部信号</option>
                        <option value={75}>≥ 75 精选</option>
                        <option value={85}>≥ 85 高分</option>
                        <option value={90}>≥ 90 Alpha</option>
                      </select>
                    </div>

                    <div className="flex items-center rounded-lg border border-[var(--loom-border)] bg-[var(--loom-surface)] p-0.5">
                      <button
                        onClick={() => setDensity("editorial")}
                        title="精读卡片模式"
                        className={`p-1.5 rounded-md cursor-pointer ${
                          density === "editorial"
                            ? "bg-[var(--loom-elevated)] text-[var(--loom-text)]"
                            : "text-[var(--loom-text-muted)]"
                        }`}
                      >
                        <LayoutGrid className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setDensity("compact")}
                        title="紧凑快讯模式"
                        className={`p-1.5 rounded-md cursor-pointer ${
                          density === "compact"
                            ? "bg-[var(--loom-elevated)] text-[var(--loom-text)]"
                            : "text-[var(--loom-text-muted)]"
                        }`}
                      >
                        <AlignJustify className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* Feed Stream */}
              {loadingFeed ? (
                <div className="space-y-3">
                  {[1, 2, 3, 4].map((n) => (
                    <div
                      key={n}
                      className="h-32 rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] animate-pulse"
                    />
                  ))}
                </div>
              ) : items.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-[var(--loom-border-strong)] p-12 text-center space-y-2">
                  <p className="text-[14px] font-medium text-[var(--loom-text)]">当前视图暂无条目</p>
                  <p className="text-[12.5px] text-[var(--loom-text-muted)]">
                    你可以调低信噪比阈值，或点击右上角「立即织网」从全球数据源同步最新情报。
                  </p>
                </div>
              ) : (
                <div className={density === "compact" ? "space-y-2" : "space-y-3.5"}>
                  {items.map((item) => (
                    <ItemCard
                      key={item.id}
                      item={item}
                      selected={selectedItem?.id === item.id}
                      density={density}
                      onOpen={handleOpenItem}
                      onToggleBookmark={(it) =>
                        handleUpdateAction(it.id, {
                          is_bookmarked: !it.user_action.is_bookmarked,
                        })
                      }
                      onToggleRead={(it) =>
                        handleUpdateAction(it.id, {
                          is_read: !it.user_action.is_read,
                        })
                      }
                    />
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </main>

      {/* Modals & Slide-Over Drawer */}
      <ReadingDrawer
        item={selectedItem}
        onClose={() => setSelectedItem(null)}
        onSaveAction={handleUpdateAction}
      />
      <CreateChannelModal
        open={showCreateChannel}
        onClose={() => setShowCreateChannel(false)}
        onCreated={loadMeta}
      />
      <CommandPalette
        open={showPalette}
        onClose={() => setShowPalette(false)}
        channels={channels}
        onSelectItem={handleOpenItem}
        onSelectView={setActiveView}
      />
    </div>
  );
}
