"use client";

import { useEffect, useState } from "react";
import {
  Bookmark,
  Check,
  Clock,
  ExternalLink,
  Layers,
  ListChecks,
  RefreshCw,
  Save,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Waypoints,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { FeedItem, SemanticSearchHit } from "@/lib/types";
import { formatRelativeTime, getScoreStyle, getSentimentBadge } from "@/lib/utils";

interface ReadingDrawerProps {
  item: FeedItem | null;
  onClose: () => void;
  onSelectRelated?: (item: FeedItem) => void;
  onReweave?: (itemId: string) => Promise<void>;
  onSaveAction: (
    itemId: string,
    patch: {
      is_read?: boolean;
      is_bookmarked?: boolean;
      interest_vote?: number;
      personal_note?: string;
    }
  ) => Promise<void>;
}

export function ReadingDrawer({
  item,
  onClose,
  onSelectRelated,
  onReweave,
  onSaveAction,
}: ReadingDrawerProps) {
  const [note, setNote] = useState("");
  const [savingNote, setSavingNote] = useState(false);
  const [reweaving, setReweaving] = useState(false);
  const [savedFlag, setSavedFlag] = useState(false);
  const [related, setRelated] = useState<SemanticSearchHit[]>([]);

  useEffect(() => {
    setNote(item?.user_action.personal_note || "");
    setSavedFlag(false);
    if (!item?.id) {
      setRelated([]);
      return;
    }
    api
      .getRelatedItems(item.id)
      .then(setRelated)
      .catch(() => setRelated([]));
  }, [item?.id, item?.user_action.personal_note]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!item) return null;

  const score = item.enrichment?.signal_score ?? 65;
  const scoreStyle = getScoreStyle(score);
  const sentiment = getSentimentBadge(item.enrichment?.sentiment || "neutral");
  const displayTitle = item.enrichment?.title_zh || item.title;

  const handleSaveNote = async () => {
    setSavingNote(true);
    try {
      await onSaveAction(item.id, { personal_note: note });
      setSavedFlag(true);
      setTimeout(() => setSavedFlag(false), 1800);
    } finally {
      setSavingNote(false);
    }
  };

  return (
    <div className="fixed inset-0 z-40 flex justify-end">
      {/* Subtle backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-black/45 backdrop-blur-[2px] transition-opacity"
      />

      {/* Drawer Panel */}
      <aside className="relative z-10 w-full max-w-2xl h-full bg-[var(--loom-surface)] border-l border-[var(--loom-border-strong)] shadow-2xl flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="px-6 py-4 border-b border-[var(--loom-border)] flex items-center justify-between gap-4 bg-[var(--loom-surface)]/95 backdrop-blur">
          <div className="flex items-center gap-2 min-w-0">
            <span
              className={`font-mono-num text-[11px] font-semibold px-2 py-0.5 rounded-md border ${scoreStyle.badge}`}
            >
              信号 {score}
            </span>
            <span className={`text-[11px] px-2 py-0.5 rounded-md border ${sentiment.cls}`}>
              {sentiment.label}
            </span>
            <span className="text-[12px] text-[var(--loom-text-muted)] truncate">
              {item.channel_name} · {item.source_name}
            </span>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            {onReweave && (
              <button
                onClick={async () => {
                  setReweaving(true);
                  try {
                    await onReweave(item.id);
                  } finally {
                    setReweaving(false);
                  }
                }}
                disabled={reweaving}
                title="拉取全文并重新 AI 编织"
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[12px] border border-[var(--loom-border)] text-[var(--loom-text-secondary)] hover:text-indigo-400 hover:border-indigo-500/35 transition-colors cursor-pointer disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${reweaving ? "animate-spin" : ""}`} />
                <span className="hidden sm:inline">{reweaving ? "编织中" : "重织"}</span>
              </button>
            )}
            <button
              onClick={() =>
                onSaveAction(item.id, { is_bookmarked: !item.user_action.is_bookmarked })
              }
              className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[12px] border transition-colors cursor-pointer ${
                item.user_action.is_bookmarked
                  ? "bg-amber-500/15 text-amber-400 border-amber-500/30"
                  : "border-[var(--loom-border)] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)]"
              }`}
            >
              <Bookmark
                className="w-3.5 h-3.5"
                fill={item.user_action.is_bookmarked ? "currentColor" : "none"}
              />
              {item.user_action.is_bookmarked ? "已收藏" : "收藏"}
            </button>
            <a
              href={item.canonical_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[12px] border border-[var(--loom-border)] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] hover:border-[var(--loom-border-strong)] transition-colors"
            >
              原文
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] hover:bg-[var(--loom-elevated)] transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Scrollable Editorial Body */}
        <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
          {/* Headline */}
          <div className="space-y-2">
            <h1 className="text-[21px] font-semibold leading-snug tracking-tight text-[var(--loom-text)]">
              {displayTitle}
            </h1>
            {item.enrichment?.title_zh && item.enrichment.title_zh !== item.title && (
              <p className="text-[13.5px] text-[var(--loom-text-muted)] leading-relaxed">
                {item.title}
              </p>
            )}
            <div className="flex items-center gap-3 text-[12px] text-[var(--loom-text-muted)] pt-1">
              {item.author && <span>作者：{item.author}</span>}
              <span className="font-mono-num">{formatRelativeTime(item.published_at)}</span>
              {item.enrichment?.reading_minutes && (
                <span className="inline-flex items-center gap-1 font-mono-num">
                  <Clock className="w-3 h-3" />约 {item.enrichment.reading_minutes} 分钟精读
                </span>
              )}
            </div>
          </div>

          {/* AI TL;DR */}
          {item.enrichment?.tldr && (
            <div className="rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-elevated)]/70 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-[11.5px] font-medium text-indigo-400">
                  <Sparkles className="w-3.5 h-3.5" />
                  AI 核心提炼 (TL;DR)
                </span>
                <span className="font-mono-num text-[10.5px] text-[var(--loom-text-muted)]">
                  {item.enrichment.llm_model}
                </span>
              </div>
              <p className="text-[14px] leading-relaxed text-[var(--loom-text)]">
                {item.enrichment.tldr}
              </p>
            </div>
          )}

          {/* Key Points */}
          {item.enrichment && item.enrichment.key_points.length > 0 && (
            <div className="space-y-2.5">
              <h3 className="text-[12px] font-semibold uppercase tracking-wider text-[var(--loom-text-muted)] flex items-center gap-1.5">
                <ListChecks className="w-3.5 h-3.5" />
                结构化要点
              </h3>
              <ul className="space-y-2">
                {item.enrichment.key_points.map((pt, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2.5 text-[13.5px] leading-relaxed text-[var(--loom-text-secondary)]"
                  >
                    <span className="font-mono-num text-[11px] text-indigo-400 bg-indigo-500/12 border border-indigo-500/20 rounded px-1.5 py-0.5 mt-0.5 shrink-0">
                      0{idx + 1}
                    </span>
                    <span>{pt}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Cross-Domain Insight */}
          {item.enrichment?.cross_domain_insight && (
            <div className="rounded-2xl border border-indigo-500/25 bg-indigo-500/[0.07] p-4 space-y-1.5">
              <div className="flex items-center gap-1.5 text-[12px] font-semibold text-indigo-400">
                <Waypoints className="w-4 h-4" />
                跨界影响推演 · Cross-Domain Insight
              </div>
              <p className="text-[13.5px] leading-relaxed text-[var(--loom-text-secondary)]">
                {item.enrichment.cross_domain_insight}
              </p>
            </div>
          )}

          {/* Related / Cross-Source Coverage */}
          {related.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-[12px] font-semibold uppercase tracking-wider text-[var(--loom-text-muted)] flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-indigo-400" />
                多源对比 & 相关脉络 ({related.length})
              </h3>
              <div className="space-y-1.5">
                {related.map(({ item: rel, similarity }) => (
                  <button
                    key={rel.id}
                    onClick={() => onSelectRelated && onSelectRelated(rel)}
                    className="w-full text-left rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)]/55 hover:bg-[var(--loom-surface-hover)] hover:border-[var(--loom-border-strong)] px-3.5 py-2.5 transition-colors cursor-pointer"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[12.5px] font-medium text-[var(--loom-text)] line-clamp-1">
                        {rel.enrichment?.title_zh || rel.title}
                      </span>
                      <span className="font-mono-num text-[10.5px] text-indigo-400 shrink-0">
                        关联 {Math.round(similarity * 100)}%
                      </span>
                    </div>
                    <p className="text-[11px] text-[var(--loom-text-muted)] mt-0.5">
                      {rel.channel_name} · {rel.source_name}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Raw Excerpt */}
          {item.raw_content && (
            <div className="space-y-2">
              <h3 className="text-[12px] font-semibold uppercase tracking-wider text-[var(--loom-text-muted)]">
                原始摘录
              </h3>
              <div className="rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)]/60 p-4 text-[13px] leading-relaxed text-[var(--loom-text-secondary)] whitespace-pre-wrap">
                {item.raw_content}
              </div>
            </div>
          )}

          {/* Personal Learning Note & Interest Feedback */}
          <div className="pt-2 border-t border-[var(--loom-border)] space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-[12px] font-semibold uppercase tracking-wider text-[var(--loom-text-muted)]">
                个人学习笔记 (Markdown)
              </h3>
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] text-[var(--loom-text-muted)] mr-1">兴趣校准：</span>
                <button
                  onClick={() =>
                    onSaveAction(item.id, {
                      interest_vote: item.user_action.interest_vote === 1 ? 0 : 1,
                    })
                  }
                  className={`p-1.5 rounded-lg border text-[11px] transition-colors cursor-pointer ${
                    item.user_action.interest_vote === 1
                      ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                      : "border-[var(--loom-border)] text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                  }`}
                  title="多推类似内容"
                >
                  <ThumbsUp className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() =>
                    onSaveAction(item.id, {
                      interest_vote: item.user_action.interest_vote === -1 ? 0 : -1,
                    })
                  }
                  className={`p-1.5 rounded-lg border text-[11px] transition-colors cursor-pointer ${
                    item.user_action.interest_vote === -1
                      ? "bg-rose-500/15 text-rose-400 border-rose-500/30"
                      : "border-[var(--loom-border)] text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                  }`}
                  title="减少此类推荐"
                >
                  <ThumbsDown className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={4}
              placeholder="记下你的思考、待查证的数据或投资/工程灵感..."
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3.5 py-2.5 text-[13px] text-[var(--loom-text)] placeholder:text-[var(--loom-text-muted)] focus:outline-none focus:border-indigo-500/60 transition-colors resize-y"
            />
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 flex-wrap">
                {(item.enrichment?.tags || []).map((t) => (
                  <span
                    key={t}
                    className="font-mono-num text-[11px] px-2 py-0.5 rounded bg-[var(--loom-elevated)] text-[var(--loom-text-muted)]"
                  >
                    #{t}
                  </span>
                ))}
              </div>
              <button
                onClick={handleSaveNote}
                disabled={savingNote}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-[12.5px] font-medium transition-colors cursor-pointer disabled:opacity-50"
              >
                {savedFlag ? <Check className="w-3.5 h-3.5" /> : <Save className="w-3.5 h-3.5" />}
                {savedFlag ? "已保存" : savingNote ? "保存中..." : "保存笔记"}
              </button>
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
