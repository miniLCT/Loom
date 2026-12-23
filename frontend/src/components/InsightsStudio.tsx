"use client";

import { useEffect, useState } from "react";
import {
  BookOpenCheck,
  Check,
  Copy,
  Download,
  FileText,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { api } from "@/lib/api";
import type { AffinityProfile, WeeklyMarkdown } from "@/lib/types";

export function InsightsStudio() {
  const [profile, setProfile] = useState<AffinityProfile | null>(null);
  const [weekly, setWeekly] = useState<WeeklyMarkdown | null>(null);
  const [days, setDays] = useState<number>(7);
  const [loadingWeekly, setLoadingWeekly] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api.getAffinityProfile().then(setProfile).catch(() => null);
  }, []);

  useEffect(() => {
    setLoadingWeekly(true);
    api
      .getWeeklyMarkdown(days)
      .then(setWeekly)
      .catch(() => setWeekly(null))
      .finally(() => setLoadingWeekly(false));
  }, [days]);

  const handleCopy = async () => {
    if (!weekly) return;
    await navigator.clipboard.writeText(weekly.markdown);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownload = () => {
    if (!weekly) return;
    const blob = new Blob([weekly.markdown], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = weekly.filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const maxTagWeight = Math.max(1, ...(profile?.top_tags.map((t) => t.weight) || [1]));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-[20px] font-semibold tracking-tight text-[var(--loom-text)]">
          个人洞察与知识周报 · Insights & Export
        </h1>
        <p className="text-[13px] text-[var(--loom-text-muted)] mt-0.5">
          零训练动态兴趣画像（基于你的收藏、笔记与点赞实时校准推荐权重）+ 一键导出适配 Obsidian / Notion 的 Markdown 学习周报。
        </p>
      </div>

      {/* Interaction Summary */}
      {profile && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: "已精读", value: profile.interactions.reads, cls: "text-[var(--loom-text)]" },
            { label: "收藏沉淀", value: profile.interactions.bookmarks, cls: "text-amber-400" },
            { label: "学习笔记", value: profile.interactions.notes, cls: "text-emerald-400" },
            { label: "正向兴趣校准", value: profile.interactions.upvotes, cls: "text-indigo-400" },
          ].map((stat) => (
            <div
              key={stat.label}
              className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-4"
            >
              <p className="text-[11.5px] text-[var(--loom-text-muted)]">{stat.label}</p>
              <p className={`font-mono-num text-[24px] font-semibold mt-1 ${stat.cls}`}>
                {stat.value}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Affinity Profile Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <section className="lg:col-span-6 rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-5 space-y-4">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-indigo-400" />
            <h2 className="text-[14.5px] font-semibold text-[var(--loom-text)]">
              动态兴趣标签权重
            </h2>
          </div>

          {!profile || profile.top_tags.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[var(--loom-border-strong)] p-6 text-center text-[12.5px] text-[var(--loom-text-muted)]">
              去信息流里收藏几篇感兴趣的文章、点个 👍 或写条笔记，Loom 就会实时绘出你的专属兴趣图谱并在「为你推荐」排序中加权。
            </div>
          ) : (
            <div className="space-y-2.5">
              {profile.top_tags.slice(0, 8).map((t) => {
                const pct = Math.max(12, Math.round((t.weight / maxTagWeight) * 100));
                return (
                  <div key={t.tag} className="space-y-1">
                    <div className="flex items-center justify-between text-[12px]">
                      <span className="font-mono-num text-[var(--loom-text)]">#{t.tag}</span>
                      <span className="font-mono-num text-[11px] text-indigo-400">
                        +{t.weight} ({t.count} 次交互)
                      </span>
                    </div>
                    <div className="h-1.5 rounded-full bg-[var(--loom-elevated)] overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-sky-400"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          {profile?.prompt_context && (
            <div className="rounded-xl bg-indigo-500/[0.07] border border-indigo-500/20 px-3.5 py-2.5 text-[12px] text-[var(--loom-text-secondary)]">
              <span className="font-medium text-indigo-400 mr-1.5">实时偏好上下文</span>
              {profile.prompt_context}
            </div>
          )}
        </section>

        <section className="lg:col-span-6 rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-5 space-y-4">
          <div className="flex items-center gap-2">
            <BookOpenCheck className="w-4 h-4 text-emerald-400" />
            <h2 className="text-[14.5px] font-semibold text-[var(--loom-text)]">
              高频偏好信息源 & 频道分布
            </h2>
          </div>

          {!profile || profile.channel_affinity.length === 0 ? (
            <p className="text-[12.5px] text-[var(--loom-text-muted)] py-6 text-center">
              暂无交互记录，阅读后将自动呈现你的频道与来源偏好。
            </p>
          ) : (
            <div className="space-y-3">
              <div className="space-y-2">
                {profile.channel_affinity.map((ch) => (
                  <div
                    key={ch.slug}
                    className="flex items-center justify-between rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)]/60 px-3.5 py-2.5"
                  >
                    <span className="flex items-center gap-2 text-[13px] font-medium text-[var(--loom-text)]">
                      <span
                        className="w-2 h-2 rounded-full"
                        style={{ backgroundColor: ch.color }}
                      />
                      {ch.name}
                    </span>
                    <span className="font-mono-num text-[11.5px] text-[var(--loom-text-muted)]">
                      权重 {ch.score} · {ch.interactions} 篇
                    </span>
                  </div>
                ))}
              </div>

              {profile.top_sources.length > 0 && (
                <div className="pt-2 border-t border-[var(--loom-border)]">
                  <p className="text-[11px] text-[var(--loom-text-muted)] mb-2">最受青睐的丝线源：</p>
                  <div className="flex flex-wrap gap-1.5">
                    {profile.top_sources.slice(0, 6).map((s) => (
                      <span
                        key={s.source_name}
                        className="text-[11.5px] px-2.5 py-1 rounded-lg bg-[var(--loom-elevated)] border border-[var(--loom-border)] text-[var(--loom-text-secondary)]"
                      >
                        {s.source_name} <span className="font-mono-num text-indigo-400">+{s.weight}</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {/* Markdown Weekly Knowledge Review Exporter */}
      <section className="rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-indigo-400" />
            <h2 className="text-[15px] font-semibold text-[var(--loom-text)]">
              Markdown 学习周报导出（Obsidian / Notion 就绪）
            </h2>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <div className="flex items-center rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)] p-0.5">
              {[7, 14, 30].map((d) => (
                <button
                  key={d}
                  onClick={() => setDays(d)}
                  className={`px-2.5 py-1 rounded-lg text-[11.5px] font-mono-num transition-colors cursor-pointer ${
                    days === d
                      ? "bg-indigo-600 text-white"
                      : "text-[var(--loom-text-muted)] hover:text-[var(--loom-text)]"
                  }`}
                >
                  {d}天
                </button>
              ))}
            </div>

            <button
              onClick={handleCopy}
              disabled={!weekly}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-elevated)] hover:bg-[var(--loom-surface-hover)] text-[12px] text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "已复制" : "复制 Markdown"}
            </button>

            <button
              onClick={handleDownload}
              disabled={!weekly}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[12px] font-medium transition-colors cursor-pointer"
            >
              <Download className="w-3.5 h-3.5" />
              下载 .md
            </button>
          </div>
        </div>

        {weekly && (
          <div className="flex items-center gap-3 text-[11.5px] font-mono-num text-[var(--loom-text-muted)]">
            <span className="inline-flex items-center gap-1 text-indigo-400">
              <Sparkles className="w-3 h-3" />
              {weekly.filename}
            </span>
            <span>· 收藏与笔记 {weekly.bookmarked_count} 条</span>
            <span>· 高分精选 {weekly.high_signal_count} 条</span>
          </div>
        )}

        {loadingWeekly ? (
          <p className="text-[13px] text-[var(--loom-text-muted)] py-10 text-center">
            正在汇总你的知识织锦...
          </p>
        ) : (
          <pre className="rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)] p-4 text-[12.5px] leading-relaxed font-mono-num text-[var(--loom-text-secondary)] whitespace-pre-wrap max-h-[460px] overflow-y-auto">
            {weekly?.markdown || "暂无内容"}
          </pre>
        )}
      </section>
    </div>
  );
}
