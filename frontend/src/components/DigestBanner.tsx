"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, RefreshCw, Sparkles, Waypoints } from "lucide-react";
import type { DailyDigest } from "@/lib/types";

interface DigestBannerProps {
  digest: DailyDigest | null;
  loading: boolean;
  onRefresh: () => void;
  onSelectItemById: (itemId: string) => void;
}

export function DigestBanner({
  digest,
  loading,
  onRefresh,
  onSelectItemById,
}: DigestBannerProps) {
  const [expanded, setExpanded] = useState(true);

  if (!digest) return null;

  return (
    <section className="relative overflow-hidden rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] shadow-sm">
      <div className="loom-weave-bg pointer-events-none absolute inset-0 opacity-35" />
      <div className="relative p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium bg-indigo-500/15 text-indigo-400 border border-indigo-500/25">
                <Sparkles className="w-3 h-3" />
                今日织锦晨报
              </span>
              <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                {digest.date_key} · {digest.item_count} 条核心信号
              </span>
            </div>
            <h2 className="text-[17px] font-semibold tracking-tight text-[var(--loom-text)]">
              {digest.headline}
            </h2>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <button
              onClick={onRefresh}
              disabled={loading}
              title="重新编织今日晨报"
              className="p-1.5 rounded-lg border border-[var(--loom-border)] bg-[var(--loom-bg)]/60 text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] hover:border-[var(--loom-border-strong)] transition-colors cursor-pointer disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            </button>
            <button
              onClick={() => setExpanded((v) => !v)}
              className="p-1.5 rounded-lg border border-[var(--loom-border)] bg-[var(--loom-bg)]/60 text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {expanded && (
          <div className="mt-3.5 space-y-3.5">
            <p className="text-[13.5px] leading-relaxed text-[var(--loom-text-secondary)]">
              {digest.executive_summary}
            </p>

            {digest.cross_domain_thread && (
              <div className="flex items-start gap-2.5 rounded-xl bg-indigo-500/[0.07] border border-indigo-500/20 px-3.5 py-2.5">
                <Waypoints className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <p className="text-[12.5px] leading-relaxed text-[var(--loom-text-secondary)]">
                  <span className="font-medium text-indigo-400 mr-1.5">跨界脉络</span>
                  {digest.cross_domain_thread}
                </p>
              </div>
            )}

            {digest.highlights.length > 0 && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-1">
                {digest.highlights.slice(0, 4).map((h, i) => (
                  <button
                    key={i}
                    onClick={() => h.item_id && onSelectItemById(h.item_id)}
                    className="text-left group rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)]/55 hover:bg-[var(--loom-surface-hover)] hover:border-[var(--loom-border-strong)] px-3 py-2.5 transition-all cursor-pointer"
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[var(--loom-text-secondary)]">
                        <span
                          className="w-1.5 h-1.5 rounded-full"
                          style={{ backgroundColor: h.channel_color }}
                        />
                        {h.channel_name}
                      </span>
                      <span className="font-mono-num text-[11px] text-indigo-400 font-medium">
                        {h.signal_score}
                      </span>
                    </div>
                    <p className="text-[12.5px] font-medium text-[var(--loom-text)] line-clamp-1 group-hover:text-indigo-400 transition-colors">
                      {h.title}
                    </p>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
