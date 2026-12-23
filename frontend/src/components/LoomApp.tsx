"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlignJustify,
  CheckCheck,
  Keyboard,
  LayoutGrid,
  Menu,
  Moon,
  RefreshCw,
  Search,
  SlidersHorizontal,
  Sun,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Channel, DailyDigest, FeedItem, Source, SyncStatus, SystemStats } from "@/lib/types";
import { CommandPalette } from "./CommandPalette";
import { CreateChannelModal } from "./CreateChannelModal";
import { DigestBanner } from "./DigestBanner";
import { InsightsStudio } from "./InsightsStudio";
import { ItemCard } from "./ItemCard";
import { PushStudio } from "./PushStudio";
import { ReadingDrawer } from "./ReadingDrawer";
import { SettingsStudio } from "./SettingsStudio";
import { type NavView, Sidebar } from "./Sidebar";
import { SourcesStudio } from "./SourcesStudio";

export function LoomApp() {
  const [activeView, setActiveView] = useState<NavView>({ type: "tapestry" });
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [density, setDensity] = useState<"editorial" | "compact">("editorial");
  const [sortMode, setSortMode] = useState<"signal" | "latest" | "personalized">("signal");
  const [sceneMode, setSceneMode] = useState<"all" | "focus" | "leisure">("all");
  const [minScore, setMinScore] = useState<number>(0);

  const [channels, setChannels] = useState<Channel[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [items, setItems] = useState<FeedItem[]>([]);
  const [digest, setDigest] = useState<DailyDigest | null>(null);
  const [stats, setStats] = useState<SystemStats | null>(null);

  const [selectedItem, setSelectedItem] = useState<FeedItem | null>(null);
  const [focusedIndex, setFocusedIndex] = useState<number>(-1);
  const [loadingFeed, setLoadingFeed] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncStatus, setSyncStatus] = useState<SyncStatus | null>(null);
  const [refreshingDigest, setRefreshingDigest] = useState(false);
  const [syncBanner, setSyncBanner] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  const [showCreateChannel, setShowCreateChannel] = useState(false);
  const [showPalette, setShowPalette] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [showShortcuts, setShowShortcuts] = useState(false);

  // Sync HTML dark class
  useEffect(() => {
    const root = document.documentElement;
    if (theme === "dark") {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [theme]);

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
      setApiError(
        `无法连接 Loom 后端 API (${(err as Error).message})，请确认 FastAPI 服务正在 8000 端口运行。`
      );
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
    if (
      activeView.type === "sources" ||
      activeView.type === "push" ||
      activeView.type === "insights" ||
      activeView.type === "settings"
    )
      return;
    setLoadingFeed(true);
    try {
      const res = await api.listItems({
        channel_slug: activeView.type === "channel" ? activeView.slug : undefined,
        mode_group:
          activeView.type === "channel" || sceneMode === "all" ? undefined : sceneMode,
        min_score: activeView.type === "high_signal" ? Math.max(80, minScore) : minScore,
        bookmarked_only: activeView.type === "library",
        sort: sortMode,
        limit: 60,
      });
      setItems(res.items);
      setFocusedIndex(-1);
      setApiError(null);
    } catch (err) {
      setApiError((err as Error).message);
    } finally {
      setLoadingFeed(false);
    }
  }, [activeView, minScore, sceneMode, sortMode]);

  useEffect(() => {
    loadMeta();
    loadDigest(false);
  }, [loadMeta, loadDigest]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  // Poll live sync progress while syncing
  useEffect(() => {
    if (!syncing) return;
    const interval = setInterval(() => {
      api.getSyncStatus().then(setSyncStatus).catch(() => null);
    }, 650);
    return () => clearInterval(interval);
  }, [syncing]);

  const handleUpdateAction = useCallback(
    async (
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
    },
    [loadMeta]
  );

  const handleOpenItem = useCallback(
    (item: FeedItem) => {
      setSelectedItem(item);
      if (!item.user_action.is_read) {
        handleUpdateAction(item.id, { is_read: true });
      }
    },
    [handleUpdateAction]
  );

  const handleReweave = async (itemId: string) => {
    const refreshed = await api.reweaveItem(itemId);
    setItems((prev) => prev.map((it) => (it.id === itemId ? refreshed : it)));
    setSelectedItem(refreshed);
  };

  // Global keyboard shortcuts: Cmd+K, J/K, Enter, B, M, O, ?
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setShowPalette((prev) => !prev);
        return;
      }

      const target = e.target as HTMLElement | null;
      const isTyping =
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable);
      if (isTyping || showPalette || showCreateChannel) return;

      const key = e.key.toLowerCase();
      if (key === "?") {
        setShowShortcuts((v) => !v);
        return;
      }

      if (
        activeView.type === "sources" ||
        activeView.type === "push" ||
        activeView.type === "insights" ||
        activeView.type === "settings" ||
        items.length === 0
      )
        return;

      if (key === "j") {
        e.preventDefault();
        setFocusedIndex((idx) => Math.min(items.length - 1, idx + 1));
      } else if (key === "k") {
        e.preventDefault();
        setFocusedIndex((idx) => Math.max(0, idx - 1));
      } else if (key === "enter" && focusedIndex >= 0 && items[focusedIndex]) {
        e.preventDefault();
        handleOpenItem(items[focusedIndex]);
      } else if (key === "b") {
        const active = selectedItem || (focusedIndex >= 0 ? items[focusedIndex] : null);
        if (active) {
          e.preventDefault();
          handleUpdateAction(active.id, { is_bookmarked: !active.user_action.is_bookmarked });
        }
      } else if (key === "m") {
        const active = selectedItem || (focusedIndex >= 0 ? items[focusedIndex] : null);
        if (active) {
          e.preventDefault();
          handleUpdateAction(active.id, { is_read: !active.user_action.is_read });
        }
      } else if (key === "o") {
        const active = selectedItem || (focusedIndex >= 0 ? items[focusedIndex] : null);
        if (active) {
          window.open(active.canonical_url, "_blank", "noopener,noreferrer");
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    activeView.type,
    focusedIndex,
    handleOpenItem,
    handleUpdateAction,
    items,
    selectedItem,
    showCreateChannel,
    showPalette,
  ]);

  const handleSyncNow = async () => {
    setSyncing(true);
    setSyncStatus({
      running: true,
      total: sources.filter((s) => s.enabled).length,
      completed: 0,
      current_source: "正在连接外部丝线数据源...",
      new_items: 0,
      skipped_items: 0,
      errors_count: 0,
      last_finished_at: null,
    });
    try {
      const res = await api.syncAllSources();
      await Promise.all([loadMeta(), loadFeed(), loadDigest(true)]);
      setSyncBanner(
        `织网同步完成：扫描 ${res.sources_processed} 个丝线源，新编织 ${res.new_items} 条情报` +
          (res.errors.length ? `（${res.errors.length} 个源暂超时）` : "")
      );
      setTimeout(() => setSyncBanner(null), 5000);
    } catch (err) {
      setSyncBanner(`同步异常：${(err as Error).message}`);
    } finally {
      setSyncing(false);
      setSyncStatus(null);
    }
  };

  const handleMarkAllRead = async () => {
    const channelSlug = activeView.type === "channel" ? activeView.slug : undefined;
    const res = await api.markAllRead(channelSlug);
    if (res.updated_count > 0) {
      await Promise.all([loadFeed(), loadMeta()]);
      setSyncBanner(`已将 ${res.updated_count} 条情报标为已读`);
      setTimeout(() => setSyncBanner(null), 3000);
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
              : activeView.type === "push"
                ? "推送编排"
                : activeView.type === "insights"
                  ? "洞察与知识周报"
                  : "引擎与系统设置";

  const isFeedView =
    activeView.type !== "sources" &&
    activeView.type !== "push" &&
    activeView.type !== "insights" &&
    activeView.type !== "settings";
  const progressPct =
    syncStatus && syncStatus.total > 0
      ? Math.min(100, Math.round((syncStatus.completed / syncStatus.total) * 100))
      : 12;

  return (
    <div className="min-h-screen flex bg-[var(--loom-bg)] text-[var(--loom-text)]">
      {/* Desktop Sidebar */}
      <div className="hidden lg:block">
        <Sidebar
          activeView={activeView}
          onSelectView={setActiveView}
          channels={channels}
          stats={stats}
          onOpenCreateChannel={() => setShowCreateChannel(true)}
        />
      </div>

      {/* Mobile Drawer Sidebar */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/55 backdrop-blur-xs"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative z-10">
            <Sidebar
              activeView={activeView}
              onSelectView={(v) => {
                setActiveView(v);
                setMobileMenuOpen(false);
              }}
              channels={channels}
              stats={stats}
              onOpenCreateChannel={() => {
                setMobileMenuOpen(false);
                setShowCreateChannel(true);
              }}
            />
          </div>
        </div>
      )}

      <main className="flex-1 min-w-0 flex flex-col">
        {/* Top Sticky Bar */}
        <header className="sticky top-0 z-20 h-14 px-4 sm:px-6 border-b border-[var(--loom-border)] bg-[var(--loom-bg)]/85 backdrop-blur-xl flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border border-[var(--loom-border)] text-[var(--loom-text-secondary)] cursor-pointer"
              aria-label="打开菜单"
            >
              <Menu className="w-4 h-4" />
            </button>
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
              onClick={() => setShowShortcuts((v) => !v)}
              title="键盘快捷键 (?)"
              className="hidden sm:inline-flex p-2 rounded-xl border border-[var(--loom-border)] bg-[var(--loom-surface)] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              <Keyboard className="w-3.5 h-3.5" />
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

        {/* Live Sync Progress Bar */}
        {syncing && syncStatus && (
          <div className="border-b border-indigo-500/25 bg-indigo-500/[0.06] px-6 py-2">
            <div className="max-w-5xl mx-auto space-y-1.5">
              <div className="flex items-center justify-between text-[12px]">
                <span className="text-indigo-300 font-medium truncate">
                  正在编织丝线 ({syncStatus.completed}/{syncStatus.total}) ·{" "}
                  {syncStatus.current_source || "收尾合成今日晨报..."}
                </span>
                <span className="font-mono-num text-[11.5px] text-indigo-400 shrink-0">
                  +{syncStatus.new_items} 新情报 · {progressPct}%
                </span>
              </div>
              <div className="h-1 w-full rounded-full bg-indigo-950/60 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-indigo-500 via-sky-400 to-violet-400 transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
            </div>
          </div>
        )}

        {/* Main Workspace Container */}
        <div className="flex-1 w-full max-w-5xl mx-auto px-4 sm:px-8 py-6 space-y-5">
          {showShortcuts && (
            <div className="rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-[12px]">
              <div className="flex flex-wrap items-center gap-3 text-[var(--loom-text-secondary)]">
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    J / K
                  </kbd>
                  上下切换
                </span>
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    Enter
                  </kbd>
                  展开精读
                </span>
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    B
                  </kbd>
                  收藏
                </span>
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    M
                  </kbd>
                  已读切换
                </span>
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    O
                  </kbd>
                  打开原文
                </span>
                <span>
                  <kbd className="font-mono-num px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] mr-1">
                    ⌘K
                  </kbd>
                  全局搜索
                </span>
              </div>
              <button
                onClick={() => setShowShortcuts(false)}
                className="p-1 text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] cursor-pointer"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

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
          ) : activeView.type === "insights" ? (
            <InsightsStudio />
          ) : activeView.type === "settings" ? (
            <SettingsStudio
              onUpdated={async () => {
                await Promise.all([loadMeta(), loadFeed(), loadDigest(true)]);
              }}
            />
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
                      按信噪比
                    </button>
                    <button
                      onClick={() => setSortMode("personalized")}
                      className={`px-3 py-1.5 rounded-lg text-[12px] font-medium transition-colors cursor-pointer ${
                        sortMode === "personalized"
                          ? "bg-[var(--loom-surface)] text-indigo-400 border border-indigo-500/35"
                          : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                      }`}
                    >
                      为你推荐
                    </button>
                    <button
                      onClick={() => setSortMode("latest")}
                      className={`px-3 py-1.5 rounded-lg text-[12px] font-medium transition-colors cursor-pointer ${
                        sortMode === "latest"
                          ? "bg-[var(--loom-surface)] text-[var(--loom-text)] border border-[var(--loom-border-strong)]"
                          : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                      }`}
                    >
                      按时间
                    </button>
                    <button
                      onClick={handleMarkAllRead}
                      title="将当前视图全部标为已读"
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[12px] text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] hover:bg-[var(--loom-surface)] transition-colors cursor-pointer"
                    >
                      <CheckCheck className="w-3.5 h-3.5" />
                      <span className="hidden sm:inline">全部已读</span>
                    </button>
                  </div>

                  <div className="flex items-center gap-2 flex-wrap">
                    {activeView.type !== "channel" && (
                      <div className="flex items-center rounded-lg border border-[var(--loom-border)] bg-[var(--loom-surface)] p-0.5 text-[11.5px]">
                        {(
                          [
                            { id: "all", label: "全部" },
                            { id: "focus", label: "专注" },
                            { id: "leisure", label: "休闲" },
                          ] as const
                        ).map((m) => (
                          <button
                            key={m.id}
                            onClick={() => setSceneMode(m.id)}
                            className={`px-2 py-1 rounded-md transition-colors cursor-pointer ${
                              sceneMode === m.id
                                ? m.id === "leisure"
                                  ? "bg-sky-500/20 text-sky-300 font-medium"
                                  : "bg-[var(--loom-elevated)] text-[var(--loom-text)] font-medium"
                                : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                            }`}
                          >
                            {m.label}
                          </button>
                        ))}
                      </div>
                    )}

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
                  {items.map((item, idx) => (
                    <ItemCard
                      key={item.id}
                      item={item}
                      selected={selectedItem?.id === item.id}
                      focused={focusedIndex === idx}
                      density={density}
                      onOpen={(it) => {
                        setFocusedIndex(idx);
                        handleOpenItem(it);
                      }}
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
        onSelectRelated={handleOpenItem}
        onReweave={handleReweave}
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
