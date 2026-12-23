"use client";

import {
  Bookmark,
  CheckCircle2,
  Clock,
  ExternalLink,
  Layers,
  StickyNote,
  Waypoints,
} from "lucide-react";
import type { FeedItem } from "@/lib/types";
import { formatRelativeTime, getScoreStyle } from "@/lib/utils";

interface ItemCardProps {
  item: FeedItem;
  selected: boolean;
  focused?: boolean;
  density: "editorial" | "compact";
  onOpen: (item: FeedItem) => void;
  onToggleBookmark: (item: FeedItem) => void;
  onToggleRead: (item: FeedItem) => void;
}

export function ItemCard({
  item,
  selected,
  focused = false,
  density,
  onOpen,
  onToggleBookmark,
  onToggleRead,
}: ItemCardProps) {
  const score = item.enrichment?.signal_score ?? 65;
  const scoreStyle = getScoreStyle(score);
  const displayTitle = item.enrichment?.title_zh || item.title;
  const hasNote = Boolean(item.user_action.personal_note?.trim());

  if (density === "compact") {
    return (
      <article
        onClick={() => onOpen(item)}
        className={`group flex items-center justify-between gap-4 px-4 py-2.5 rounded-xl border transition-all cursor-pointer ${
          selected || focused
            ? "border-indigo-500/55 bg-indigo-500/[0.06] ring-1 ring-indigo-500/25"
            : "border-[var(--loom-border)] bg-[var(--loom-surface)] hover:bg-[var(--loom-surface-hover)] hover:border-[var(--loom-border-strong)]"
        } ${item.user_action.is_read ? "opacity-65" : ""}`}
      >
        <div className="flex items-center gap-3 min-w-0">
          <span
            className={`font-mono-num text-[11px] font-semibold px-1.5 py-0.5 rounded border shrink-0 ${scoreStyle.badge}`}
          >
            {score}
          </span>
          <span
            className="w-2 h-2 rounded-full shrink-0"
            style={{ backgroundColor: item.channel_color }}
            title={item.channel_name}
          />
          <h3 className="text-[13.5px] font-medium text-[var(--loom-text)] truncate group-hover:text-indigo-400 transition-colors">
            {displayTitle}
          </h3>
        </div>
        <div className="flex items-center gap-3 shrink-0 text-[11px] text-[var(--loom-text-muted)]">
          <span className="hidden sm:inline truncate max-w-[140px]">{item.source_name}</span>
          <span className="font-mono-num">{formatRelativeTime(item.published_at)}</span>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggleBookmark(item);
            }}
            className={`p-1 rounded hover:bg-[var(--loom-elevated)] cursor-pointer ${
              item.user_action.is_bookmarked ? "text-amber-400" : "opacity-0 group-hover:opacity-100"
            }`}
          >
            <Bookmark
              className="w-3.5 h-3.5"
              fill={item.user_action.is_bookmarked ? "currentColor" : "none"}
            />
          </button>
        </div>
      </article>
    );
  }

  return (
    <article
      onClick={() => onOpen(item)}
      className={`group relative rounded-2xl border p-4 sm:p-5 transition-all duration-150 cursor-pointer ${
        selected || focused
          ? "border-indigo-500/55 bg-indigo-500/[0.05] shadow-[0_0_0_1px_rgba(129,140,248,0.22)]"
          : "border-[var(--loom-border)] bg-[var(--loom-surface)] hover:bg-[var(--loom-surface-hover)] hover:border-[var(--loom-border-strong)]"
      } ${item.user_action.is_read ? "opacity-70" : ""}`}
    >
      {/* Top Meta Row */}
      <div className="flex items-center justify-between gap-3 mb-2.5">
        <div className="flex items-center gap-2 flex-wrap">
          <span
            className={`font-mono-num text-[11px] font-semibold px-2 py-0.5 rounded-md border ${scoreStyle.badge}`}
          >
            {score} · {scoreStyle.label}
          </span>
          <span className="inline-flex items-center gap-1.5 text-[11.5px] font-medium text-[var(--loom-text-secondary)] px-2 py-0.5 rounded-md bg-[var(--loom-elevated)] border border-[var(--loom-border)]">
            <span
              className="w-1.5 h-1.5 rounded-full"
              style={{ backgroundColor: item.channel_color }}
            />
            {item.channel_name}
          </span>
          <span className="text-[11.5px] text-[var(--loom-text-muted)]">{item.source_name}</span>
          {item.cluster_count > 1 && (
            <span className="inline-flex items-center gap-1 text-[11px] font-mono-num text-indigo-400 bg-indigo-500/10 px-1.5 py-0.5 rounded">
              <Layers className="w-3 h-3" />+{item.cluster_count - 1} 同源
            </span>
          )}
        </div>

        <div className="flex items-center gap-1 text-[11.5px] text-[var(--loom-text-muted)] shrink-0">
          <span className="font-mono-num">{formatRelativeTime(item.published_at)}</span>
        </div>
      </div>

      {/* Title */}
      <h3 className="text-[15.5px] font-semibold leading-snug text-[var(--loom-text)] group-hover:text-indigo-400 transition-colors">
        {displayTitle}
      </h3>
      {item.enrichment?.title_zh && item.enrichment.title_zh !== item.title && (
        <p className="text-[12px] text-[var(--loom-text-muted)] mt-0.5 line-clamp-1">
          {item.title}
        </p>
      )}

      {/* TL;DR */}
      {item.enrichment?.tldr && (
        <p className="mt-2.5 text-[13.5px] leading-relaxed text-[var(--loom-text-secondary)] line-clamp-2">
          {item.enrichment.tldr}
        </p>
      )}

      {/* Cross-domain hint preview */}
      {item.enrichment?.cross_domain_insight && score >= 82 && (
        <div className="mt-3 flex items-start gap-2 rounded-xl bg-[var(--loom-elevated)]/80 border border-[var(--loom-border)] px-3 py-2">
          <Waypoints className="w-3.5 h-3.5 text-indigo-400 shrink-0 mt-0.5" />
          <p className="text-[12px] leading-relaxed text-[var(--loom-text-secondary)] line-clamp-1">
            {item.enrichment.cross_domain_insight}
          </p>
        </div>
      )}

      {/* Bottom Tags & Hover Actions */}
      <div className="mt-3.5 flex items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 flex-wrap">
          {(item.enrichment?.tags || []).slice(0, 4).map((tag) => (
            <span
              key={tag}
              className="text-[11px] font-mono-num px-2 py-0.5 rounded-md bg-[var(--loom-bg)] border border-[var(--loom-border)] text-[var(--loom-text-muted)]"
            >
              #{tag}
            </span>
          ))}
          {item.enrichment?.reading_minutes && (
            <span className="inline-flex items-center gap-1 text-[11px] font-mono-num text-[var(--loom-text-muted)] ml-1">
              <Clock className="w-3 h-3" />
              {item.enrichment.reading_minutes}m
            </span>
          )}
          {hasNote && (
            <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400 ml-1">
              <StickyNote className="w-3 h-3" />
              已记笔记
            </span>
          )}
        </div>

        <div className="flex items-center gap-1">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggleRead(item);
            }}
            title={item.user_action.is_read ? "标为未读" : "标为已读"}
            className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
              item.user_action.is_read
                ? "text-emerald-400 bg-emerald-500/10"
                : "text-[var(--loom-text-muted)] opacity-0 group-hover:opacity-100 hover:bg-[var(--loom-elevated)] hover:text-[var(--loom-text)]"
            }`}
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onToggleBookmark(item);
            }}
            title={item.user_action.is_bookmarked ? "取消收藏" : "收藏到知识库"}
            className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
              item.user_action.is_bookmarked
                ? "text-amber-400 bg-amber-500/10"
                : "text-[var(--loom-text-muted)] opacity-0 group-hover:opacity-100 hover:bg-[var(--loom-elevated)] hover:text-[var(--loom-text)]"
            }`}
          >
            <Bookmark
              className="w-3.5 h-3.5"
              fill={item.user_action.is_bookmarked ? "currentColor" : "none"}
            />
          </button>
          <a
            href={item.canonical_url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            title="打开原文链接"
            className="p-1.5 rounded-lg text-[var(--loom-text-muted)] opacity-0 group-hover:opacity-100 hover:bg-[var(--loom-elevated)] hover:text-[var(--loom-text)] transition-colors"
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>
      </div>
    </article>
  );
}
