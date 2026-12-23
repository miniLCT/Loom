"use client";

import { useEffect, useState } from "react";
import { Search, Sparkles, X } from "lucide-react";
import { api } from "@/lib/api";
import type { Channel, FeedItem, SemanticSearchHit } from "@/lib/types";
import type { NavView } from "./Sidebar";

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  channels: Channel[];
  onSelectItem: (item: FeedItem) => void;
  onSelectView: (view: NavView) => void;
}

export function CommandPalette({
  open,
  onClose,
  channels,
  onSelectItem,
  onSelectView,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<SemanticSearchHit[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    if (!open) {
      setQuery("");
      setHits([]);
      return;
    }
    const timer = setTimeout(() => {
      if (!query.trim()) {
        setHits([]);
        return;
      }
      setSearching(true);
      api
        .semanticSearch(query.trim(), 10)
        .then(setHits)
        .catch(() => setHits([]))
        .finally(() => setSearching(false));
    }, 180);
    return () => clearTimeout(timer);
  }, [query, open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[14vh] p-4">
      <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={onClose} />
      <div className="relative z-10 w-full max-w-xl rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] shadow-2xl overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3.5 border-b border-[var(--loom-border)]">
          <Search className="w-4 h-4 text-indigo-400 shrink-0" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="语义搜索论文、行情、标签或你的个人笔记..."
            className="flex-1 bg-transparent text-[14px] text-[var(--loom-text)] placeholder:text-[var(--loom-text-muted)] focus:outline-none"
          />
          <button onClick={onClose} className="p-1 text-[var(--loom-text-muted)] cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-96 overflow-y-auto p-2 space-y-2">
          {!query.trim() ? (
            <div className="p-2 space-y-1">
              <p className="px-2 pb-1 text-[11px] uppercase tracking-wider text-[var(--loom-text-muted)]">
                快速跳转频道
              </p>
              {channels.map((ch) => (
                <button
                  key={ch.id}
                  onClick={() => {
                    onSelectView({ type: "channel", slug: ch.slug });
                    onClose();
                  }}
                  className="w-full flex items-center justify-between px-3 py-2 rounded-xl hover:bg-[var(--loom-surface-hover)] text-left cursor-pointer"
                >
                  <span className="flex items-center gap-2 text-[13px] text-[var(--loom-text)]">
                    <span className="w-2 h-2 rounded-full" style={{ backgroundColor: ch.color }} />
                    {ch.name}
                  </span>
                  <span className="text-[11px] text-[var(--loom-text-muted)] truncate max-w-[260px]">
                    {ch.description}
                  </span>
                </button>
              ))}
            </div>
          ) : searching ? (
            <p className="text-[12.5px] text-[var(--loom-text-muted)] text-center py-8">
              语义向量检索中...
            </p>
          ) : hits.length === 0 ? (
            <p className="text-[12.5px] text-[var(--loom-text-muted)] text-center py-8">
              未找到与「{query}」语义相关的情报条目
            </p>
          ) : (
            hits.map(({ item, similarity }) => (
              <button
                key={item.id}
                onClick={() => {
                  onSelectItem(item);
                  onClose();
                }}
                className="w-full text-left px-3 py-2.5 rounded-xl hover:bg-[var(--loom-surface-hover)] transition-colors cursor-pointer"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[13px] font-medium text-[var(--loom-text)] line-clamp-1">
                    {item.enrichment?.title_zh || item.title}
                  </span>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <span className="font-mono-num text-[10.5px] px-1.5 py-0.5 rounded bg-indigo-500/12 text-indigo-400">
                      匹配 {Math.round(similarity * 100)}%
                    </span>
                    <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                      {item.enrichment?.signal_score ?? 65}
                    </span>
                  </div>
                </div>
                <p className="text-[11.5px] text-[var(--loom-text-muted)] line-clamp-1 mt-0.5 flex items-center gap-1.5">
                  <Sparkles className="w-3 h-3 text-indigo-400 shrink-0" />
                  {item.channel_name} · {item.enrichment?.tldr || item.source_name}
                </p>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
