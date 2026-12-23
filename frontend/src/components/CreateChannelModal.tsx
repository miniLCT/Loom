"use client";

import { useState } from "react";
import { Sparkles, X } from "lucide-react";
import { api } from "@/lib/api";

interface CreateChannelModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: () => Promise<void>;
}

const PRESETS = [
  {
    label: "滑雪 & 户外",
    slug: "skiing",
    name: "滑雪 & 户外",
    description: "雪场粉雪预报、单双板装备评测与路线攻略",
    color: "#67E8F9",
    icon: "mountain-snow",
    mode_group: "leisure",
  },
  {
    label: "游戏世界",
    slug: "gaming",
    name: "游戏世界",
    description: "独立精品、主机大作评测、Steam 趋势与游戏开发",
    color: "#FB7185",
    icon: "gamepad-2",
    mode_group: "leisure",
  },
];

const COLORS = ["#818CF8", "#38BDF8", "#F59E0B", "#C084FC", "#67E8F9", "#FB7185", "#34D399"];

export function CreateChannelModal({ open, onClose, onCreated }: CreateChannelModalProps) {
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [color, setColor] = useState("#67E8F9");
  const [icon, setIcon] = useState("mountain-snow");
  const [modeGroup, setModeGroup] = useState("leisure");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const applyPreset = (p: (typeof PRESETS)[number]) => {
    setSlug(p.slug);
    setName(p.name);
    setDescription(p.description);
    setColor(p.color);
    setIcon(p.icon);
    setModeGroup(p.mode_group);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await api.createChannel({
        slug: slug.trim().toLowerCase(),
        name: name.trim(),
        description: description.trim(),
        color,
        icon,
        mode_group: modeGroup,
      });
      await onCreated();
      setSlug("");
      setName("");
      setDescription("");
      onClose();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={onClose} />
      <form
        onSubmit={handleSubmit}
        className="relative z-10 w-full max-w-md rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-6 shadow-2xl space-y-4"
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-400" />
            <h2 className="text-[16px] font-semibold text-[var(--loom-text)]">扩展新的兴趣频道</h2>
          </div>
          <button type="button" onClick={onClose} className="p-1 text-[var(--loom-text-muted)] cursor-pointer">
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Quick Presets */}
        <div className="space-y-1.5">
          <p className="text-[11px] text-[var(--loom-text-muted)]">一键填充灵感模板：</p>
          <div className="flex items-center gap-2">
            {PRESETS.map((p) => (
              <button
                key={p.slug}
                type="button"
                onClick={() => applyPreset(p)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-[var(--loom-border-strong)] bg-[var(--loom-elevated)] hover:border-indigo-500/40 text-[12px] text-[var(--loom-text)] transition-colors cursor-pointer"
              >
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: p.color }} />
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">频道名称</label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="滑雪 & 户外"
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
            />
          </div>
          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">英文 Slug</label>
            <input
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="skiing"
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] font-mono-num text-[var(--loom-text)]"
            />
          </div>
        </div>

        <div>
          <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">简介</label>
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="一句话描述这个兴趣方向"
            className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">场景分组</label>
            <select
              value={modeGroup}
              onChange={(e) => setModeGroup(e.target.value)}
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
            >
              <option value="focus">核心专注 (Focus)</option>
              <option value="leisure">兴趣扩展 (Leisure)</option>
            </select>
          </div>
          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">主题色标</label>
            <div className="flex items-center gap-1.5 pt-1.5">
              {COLORS.map((c) => (
                <button
                  key={c}
                  type="button"
                  onClick={() => setColor(c)}
                  className={`w-5 h-5 rounded-full transition-transform cursor-pointer ${
                    color === c ? "scale-125 ring-2 ring-white/70" : "opacity-75 hover:opacity-100"
                  }`}
                  style={{ backgroundColor: c }}
                />
              ))}
            </div>
          </div>
        </div>

        {error && <p className="text-[12px] text-rose-400">{error}</p>}

        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl border border-[var(--loom-border)] text-[13px] text-[var(--loom-text-secondary)] cursor-pointer"
          >
            取消
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[13px] font-medium cursor-pointer disabled:opacity-50"
          >
            {submitting ? "创建中..." : "创建频道"}
          </button>
        </div>
      </form>
    </div>
  );
}
