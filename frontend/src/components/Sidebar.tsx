"use client";

import {
  BarChart3,
  BellRing,
  Bookmark,
  Brain,
  Coins,
  Cpu,
  Flame,
  Gamepad2,
  Layers,
  MountainSnow,
  Plus,
  Radio,
  Settings,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import type { Channel, SystemStats } from "@/lib/types";
import { LoomLogo } from "./LoomLogo";

export type NavView =
  | { type: "tapestry" }
  | { type: "high_signal" }
  | { type: "library" }
  | { type: "channel"; slug: string }
  | { type: "sources" }
  | { type: "push" }
  | { type: "insights" }
  | { type: "settings" };

function ChannelIcon({ name, color }: { name: string; color: string }) {
  const props = { className: "w-4 h-4 shrink-0", style: { color } };
  switch (name) {
    case "brain":
      return <Brain {...props} />;
    case "cpu":
      return <Cpu {...props} />;
    case "trending-up":
      return <TrendingUp {...props} />;
    case "coins":
      return <Coins {...props} />;
    case "gamepad-2":
      return <Gamepad2 {...props} />;
    case "mountain-snow":
      return <MountainSnow {...props} />;
    default:
      return <Sparkles {...props} />;
  }
}

interface SidebarProps {
  activeView: NavView;
  onSelectView: (view: NavView) => void;
  channels: Channel[];
  stats: SystemStats | null;
  onOpenCreateChannel: () => void;
}

export function Sidebar({
  activeView,
  onSelectView,
  channels,
  stats,
  onOpenCreateChannel,
}: SidebarProps) {
  const focusChannels = channels.filter((c) => c.mode_group !== "leisure");
  const leisureChannels = channels.filter((c) => c.mode_group === "leisure");

  const navBtnClass = (active: boolean) =>
    `w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-[13px] transition-all duration-150 cursor-pointer ${
      active
        ? "bg-indigo-500/12 text-indigo-400 font-medium shadow-[inset_0_0_0_1px_rgba(129,140,248,0.22)]"
        : "text-[var(--loom-text-secondary)] hover:bg-[var(--loom-surface-hover)] hover:text-[var(--loom-text)]"
    }`;

  return (
    <aside className="w-64 shrink-0 h-screen sticky top-0 border-r border-[var(--loom-border)] bg-[var(--loom-surface)]/80 backdrop-blur-xl flex flex-col justify-between select-none">
      <div className="p-4 flex flex-col gap-5 overflow-y-auto">
        {/* Brand */}
        <div className="flex items-center justify-between px-1">
          <button
            onClick={() => onSelectView({ type: "tapestry" })}
            className="flex items-center gap-2.5 group cursor-pointer"
          >
            <LoomLogo size={28} />
            <div className="text-left">
              <div className="text-[15px] font-semibold tracking-tight text-[var(--loom-text)] flex items-center gap-1.5">
                Loom
                <span className="text-[10px] font-mono-num uppercase px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-400 border border-indigo-500/20">
                  织讯
                </span>
              </div>
              <p className="text-[11px] text-[var(--loom-text-muted)] leading-none mt-0.5">
                Personal Signal Terminal
              </p>
            </div>
          </button>
        </div>

        {/* Core Views */}
        <div className="space-y-0.5">
          <p className="px-2.5 pb-1.5 text-[10px] font-medium uppercase tracking-wider text-[var(--loom-text-muted)]">
            信息织锦
          </p>
          <button
            onClick={() => onSelectView({ type: "tapestry" })}
            className={navBtnClass(activeView.type === "tapestry")}
          >
            <span className="flex items-center gap-2.5">
              <Layers className="w-4 h-4" />
              今日织锦
            </span>
            {stats && stats.unread_items > 0 && (
              <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                {stats.unread_items}
              </span>
            )}
          </button>
          <button
            onClick={() => onSelectView({ type: "high_signal" })}
            className={navBtnClass(activeView.type === "high_signal")}
          >
            <span className="flex items-center gap-2.5">
              <Flame className="w-4 h-4 text-amber-400" />
              高分精选 ≥80
            </span>
            {stats && (
              <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                {stats.high_signal_items}
              </span>
            )}
          </button>
          <button
            onClick={() => onSelectView({ type: "library" })}
            className={navBtnClass(activeView.type === "library")}
          >
            <span className="flex items-center gap-2.5">
              <Bookmark className="w-4 h-4 text-emerald-400" />
              收藏与笔记
            </span>
            {stats && stats.bookmarked_items > 0 && (
              <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                {stats.bookmarked_items}
              </span>
            )}
          </button>
        </div>

        {/* Focus Channels */}
        <div className="space-y-0.5">
          <div className="flex items-center justify-between px-2.5 pb-1.5">
            <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--loom-text-muted)]">
              核心频道
            </p>
            <button
              onClick={onOpenCreateChannel}
              title="新增兴趣频道（如游戏、滑雪）"
              className="p-0.5 rounded hover:bg-[var(--loom-surface-hover)] text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
            </button>
          </div>
          {focusChannels.map((ch) => {
            const isActive = activeView.type === "channel" && activeView.slug === ch.slug;
            return (
              <button
                key={ch.id}
                onClick={() => onSelectView({ type: "channel", slug: ch.slug })}
                className={navBtnClass(isActive)}
              >
                <span className="flex items-center gap-2.5 truncate">
                  <ChannelIcon name={ch.icon} color={ch.color} />
                  <span className="truncate">{ch.name}</span>
                </span>
                {ch.unread_count > 0 && (
                  <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                    {ch.unread_count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Leisure / Extended Channels */}
        <div className="space-y-0.5">
          <div className="flex items-center justify-between px-2.5 pb-1.5">
            <p className="text-[10px] font-medium uppercase tracking-wider text-[var(--loom-text-muted)]">
              兴趣扩展 · 娱乐与运动
            </p>
          </div>
          {leisureChannels.length > 0 ? (
            leisureChannels.map((ch) => {
              const isActive = activeView.type === "channel" && activeView.slug === ch.slug;
              return (
                <button
                  key={ch.id}
                  onClick={() => onSelectView({ type: "channel", slug: ch.slug })}
                  className={navBtnClass(isActive)}
                >
                  <span className="flex items-center gap-2.5 truncate">
                    <ChannelIcon name={ch.icon} color={ch.color} />
                    <span className="truncate">{ch.name}</span>
                  </span>
                  {ch.unread_count > 0 && (
                    <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)]">
                      {ch.unread_count}
                    </span>
                  )}
                </button>
              );
            })
          ) : (
            <button
              onClick={onOpenCreateChannel}
              className="w-full px-2.5 py-2 rounded-lg border border-dashed border-[var(--loom-border-strong)] text-[12px] text-[var(--loom-text-muted)] hover:text-[var(--loom-text)] hover:border-indigo-500/40 transition-colors flex items-center gap-2 cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>添加滑雪 / 游戏频道...</span>
            </button>
          )}
        </div>

        {/* Studio Links */}
        <div className="space-y-0.5">
          <p className="px-2.5 pb-1.5 text-[10px] font-medium uppercase tracking-wider text-[var(--loom-text-muted)]">
            编织工作台
          </p>
          <button
            onClick={() => onSelectView({ type: "sources" })}
            className={navBtnClass(activeView.type === "sources")}
          >
            <span className="flex items-center gap-2.5">
              <Radio className="w-4 h-4" />
              丝线数据源
            </span>
            {stats && (
              <span className="font-mono-num text-[11px] text-emerald-400">
                {stats.healthy_sources}/{stats.total_sources}
              </span>
            )}
          </button>
          <button
            onClick={() => onSelectView({ type: "push" })}
            className={navBtnClass(activeView.type === "push")}
          >
            <span className="flex items-center gap-2.5">
              <BellRing className="w-4 h-4" />
              推送编排
            </span>
          </button>
          <button
            onClick={() => onSelectView({ type: "insights" })}
            className={navBtnClass(activeView.type === "insights")}
          >
            <span className="flex items-center gap-2.5">
              <BarChart3 className="w-4 h-4 text-sky-400" />
              洞察与周报
            </span>
          </button>
          <button
            onClick={() => onSelectView({ type: "settings" })}
            className={navBtnClass(activeView.type === "settings")}
          >
            <span className="flex items-center gap-2.5">
              <Settings className="w-4 h-4" />
              系统设置
            </span>
          </button>
        </div>
      </div>

      {/* Bottom Engine Status */}
      <div className="p-3.5 border-t border-[var(--loom-border)]">
        <button
          onClick={() => onSelectView({ type: "settings" })}
          className="w-full text-left rounded-lg bg-[var(--loom-elevated)] hover:bg-[var(--loom-surface-hover)] border border-[var(--loom-border)] px-3 py-2.5 transition-colors cursor-pointer"
        >
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-[var(--loom-text-secondary)]">
              AI Weave 引擎
            </span>
            <span
              className={`w-2 h-2 rounded-full ${
                stats?.llm_enabled ? "bg-emerald-400 shadow-[0_0_8px_#34d399]" : "bg-indigo-400"
              }`}
            />
          </div>
          <p className="text-[11px] font-mono-num text-[var(--loom-text-muted)] truncate mt-1">
            {stats?.llm_model || "点击配置 LLM Key..."}
          </p>
        </button>
      </div>
    </aside>
  );
}
