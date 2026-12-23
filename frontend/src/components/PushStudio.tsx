"use client";

import { useEffect, useState } from "react";
import { BellRing, Eye, Plus, Send, Sparkles, Trash2, X } from "lucide-react";
import { api } from "@/lib/api";
import type { Channel, PushLog, PushPreview, PushRule } from "@/lib/types";
import { formatRelativeTime } from "@/lib/utils";

interface PushStudioProps {
  channels: Channel[];
}

export function PushStudio({ channels }: PushStudioProps) {
  const [rules, setRules] = useState<PushRule[]>([]);
  const [logs, setLogs] = useState<PushLog[]>([]);
  const [selectedRuleId, setSelectedRuleId] = useState<string | null>(null);
  const [preview, setPreview] = useState<PushPreview | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [sending, setSending] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [showAdd, setShowAdd] = useState(false);

  // Add rule state
  const [name, setName] = useState("");
  const [notifierType, setNotifierType] = useState<"feishu" | "telegram" | "email" | "webhook">("feishu");
  const [triggerType, setTriggerType] = useState<"daily_digest" | "realtime">("daily_digest");
  const [scheduleTime, setScheduleTime] = useState("08:30");
  const [minScore, setMinScore] = useState(80);
  const [selectedSlugs, setSelectedSlugs] = useState<string[]>([]);
  const [targetEndpoint, setTargetEndpoint] = useState("");

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 4500);
  };

  const loadAll = async () => {
    const [rList, lList] = await Promise.all([api.listPushRules(), api.recentPushLogs()]);
    setRules(rList);
    setLogs(lList);
    if (!selectedRuleId && rList.length > 0) {
      setSelectedRuleId(rList[0].id);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selectedRuleId) return;
    setLoadingPreview(true);
    api
      .previewPushRule(selectedRuleId)
      .then(setPreview)
      .catch(() => setPreview(null))
      .finally(() => setLoadingPreview(false));
  }, [selectedRuleId]);

  const handleTestPush = async (rule: PushRule, dryRun: boolean) => {
    setSending(true);
    try {
      const log = await api.testPushRule(rule.id, dryRun);
      await loadAll();
      if (log.status === "dry_run") {
        notify(`演练成功：已按规则生成 ${log.items_sent} 条情报卡片并写入审计日志`);
      } else if (log.status === "sent") {
        notify(`真实推送成功：已向 ${rule.notifier_type} 发送 ${log.items_sent} 条高分情报`);
      } else {
        notify(`推送未发往外部：${log.error_message}`);
      }
    } finally {
      setSending(false);
    }
  };

  const handleCreateRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    const cfg =
      notifierType === "feishu"
        ? { webhook_url: targetEndpoint.trim() }
        : notifierType === "telegram"
          ? { chat_id: targetEndpoint.trim() }
          : notifierType === "email"
            ? { to_email: targetEndpoint.trim() }
            : { url: targetEndpoint.trim() };
    const created = await api.createPushRule({
      name: name.trim(),
      notifier_type: notifierType,
      notifier_config: cfg,
      trigger_type: triggerType,
      schedule_time: scheduleTime,
      channel_slugs: selectedSlugs,
      min_signal_score: minScore,
      max_items: triggerType === "realtime" ? 3 : 6,
    });
    setName("");
    setTargetEndpoint("");
    setSelectedSlugs([]);
    setShowAdd(false);
    await loadAll();
    setSelectedRuleId(created.id);
    notify(`推送规则「${created.name}」已创建`);
  };

  const handleToggleRule = async (rule: PushRule) => {
    await api.updatePushRule(rule.id, { enabled: !rule.enabled });
    await loadAll();
  };

  const handleDeleteRule = async (id: string) => {
    await api.deletePushRule(id);
    if (selectedRuleId === id) setSelectedRuleId(null);
    await loadAll();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-[20px] font-semibold tracking-tight text-[var(--loom-text)]">
            智能推送编排 · Push Studio
          </h1>
          <p className="text-[13px] text-[var(--loom-text-muted)] mt-0.5">
            支持飞书卡片、Telegram Bot 与通用 Webhook。按信噪比阈值与时段自动推送，点击左侧规则实时预览效果。
          </p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[12.5px] font-medium transition-colors cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          新建推送规则
        </button>
      </div>

      {toast && (
        <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/10 px-4 py-2.5 text-[13px] text-indigo-300">
          {toast}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left: Rules List */}
        <div className="lg:col-span-5 space-y-3">
          {rules.map((rule) => {
            const active = rule.id === selectedRuleId;
            return (
              <div
                key={rule.id}
                onClick={() => setSelectedRuleId(rule.id)}
                className={`rounded-2xl border p-4 transition-all cursor-pointer ${
                  active
                    ? "border-indigo-500/50 bg-indigo-500/[0.06]"
                    : "border-[var(--loom-border)] bg-[var(--loom-surface)] hover:border-[var(--loom-border-strong)]"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <BellRing className="w-4 h-4 text-indigo-400" />
                      <h3 className="text-[14px] font-semibold text-[var(--loom-text)]">
                        {rule.name}
                      </h3>
                    </div>
                    <div className="flex items-center gap-2 mt-1.5 text-[11.5px] font-mono-num text-[var(--loom-text-muted)]">
                      <span className="uppercase px-1.5 py-0.5 rounded bg-[var(--loom-elevated)] border border-[var(--loom-border)] text-[var(--loom-text-secondary)]">
                        {rule.notifier_type}
                      </span>
                      <span>{rule.trigger_type === "daily_digest" ? `每日 ${rule.schedule_time}` : "实时高分突发"}</span>
                      <span>· 分数 ≥ {rule.min_signal_score}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleToggleRule(rule);
                      }}
                      className={`px-2 py-0.5 rounded-md text-[11px] border cursor-pointer ${
                        rule.enabled
                          ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/25"
                          : "bg-zinc-500/10 text-zinc-400 border-zinc-500/20"
                      }`}
                    >
                      {rule.enabled ? "运行中" : "已暂停"}
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteRule(rule.id);
                      }}
                      className="p-1 rounded text-[var(--loom-text-muted)] hover:text-rose-400 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <div className="mt-3.5 flex items-center gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleTestPush(rule, true);
                    }}
                    disabled={sending}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-[var(--loom-border)] text-[11.5px] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] cursor-pointer"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    模拟演练
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleTestPush(rule, false);
                    }}
                    disabled={sending}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-600/90 hover:bg-indigo-500 text-white text-[11.5px] font-medium cursor-pointer"
                  >
                    <Send className="w-3 h-3" />
                    真实推送测试
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right: Live Message Card Preview */}
        <div className="lg:col-span-7 rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 text-[12.5px] font-semibold text-indigo-400">
              <Sparkles className="w-4 h-4" />
              推送卡片实时渲染预览
            </span>
            {preview && (
              <span className="font-mono-num text-[11px] text-[var(--loom-text-muted)] uppercase">
                {preview.notifier_type} · 命中 {preview.item_count} 条
              </span>
            )}
          </div>

          {loadingPreview ? (
            <p className="text-[13px] text-[var(--loom-text-muted)] py-10 text-center">
              正在实时编织预览卡片...
            </p>
          ) : preview ? (
            <div className="rounded-xl border border-[var(--loom-border)] bg-[var(--loom-bg)] p-4 text-[12.5px] leading-relaxed font-mono-num text-[var(--loom-text-secondary)] whitespace-pre-wrap max-h-[420px] overflow-y-auto">
              {preview.markdown_body}
            </div>
          ) : (
            <p className="text-[13px] text-[var(--loom-text-muted)] py-10 text-center">
              请在左侧选择一条规则预览推送效果。
            </p>
          )}
        </div>
      </div>

      {/* Recent Push Audit Logs */}
      {logs.length > 0 && (
        <div className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-4 space-y-2.5">
          <h3 className="text-[12px] font-semibold uppercase tracking-wider text-[var(--loom-text-muted)]">
            最近推送日志
          </h3>
          <div className="divide-y divide-[var(--loom-border)]">
            {logs.slice(0, 6).map((lg) => (
              <div key={lg.id} className="py-2 flex items-center justify-between text-[12px] gap-3">
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className={`font-mono-num uppercase px-1.5 py-0.5 rounded text-[10.5px] ${
                      lg.status === "sent"
                        ? "bg-emerald-500/15 text-emerald-400"
                        : lg.status === "dry_run"
                          ? "bg-indigo-500/15 text-indigo-400"
                          : "bg-amber-500/15 text-amber-400"
                    }`}
                  >
                    {lg.status}
                  </span>
                  <span className="text-[var(--loom-text-secondary)] truncate">
                    {lg.error_message || `已编织 ${lg.items_sent} 条高分情报`}
                  </span>
                </div>
                <span className="font-mono-num text-[var(--loom-text-muted)] shrink-0">
                  {formatRelativeTime(lg.sent_at)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Create Rule Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={() => setShowAdd(false)} />
          <form
            onSubmit={handleCreateRule}
            className="relative z-10 w-full max-w-md rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-[16px] font-semibold text-[var(--loom-text)]">新建推送规则</h2>
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="p-1 rounded text-[var(--loom-text-muted)] cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">规则名称</label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="例如：晚间轻松频道简报（滑雪与游戏）"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
              />
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">推送通道</label>
                <select
                  value={notifierType}
                  onChange={(e) =>
                    setNotifierType(e.target.value as "feishu" | "telegram" | "email" | "webhook")
                  }
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-2.5 py-2 text-[12.5px] text-[var(--loom-text)]"
                >
                  <option value="feishu">飞书卡片</option>
                  <option value="telegram">Telegram Bot</option>
                  <option value="email">HTML 邮件日报</option>
                  <option value="webhook">通用 Webhook</option>
                </select>
              </div>
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">触发模式</label>
                <select
                  value={triggerType}
                  onChange={(e) => setTriggerType(e.target.value as "daily_digest" | "realtime")}
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-2.5 py-2 text-[12.5px] text-[var(--loom-text)]"
                >
                  <option value="daily_digest">定时织锦日报</option>
                  <option value="realtime">高分突发实时提醒</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                  {triggerType === "daily_digest" ? "每日推送时间 (HH:MM)" : "突发模式（实时监测）"}
                </label>
                <input
                  disabled={triggerType === "realtime"}
                  value={scheduleTime}
                  onChange={(e) => setScheduleTime(e.target.value)}
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-2.5 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)] disabled:opacity-45"
                />
              </div>
              <div>
                <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">最低信噪比分数</label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={minScore}
                  onChange={(e) => setMinScore(Number(e.target.value))}
                  className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-2.5 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
                />
              </div>
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                限定频道（不选则聚合全部频道）
              </label>
              <div className="flex flex-wrap gap-1.5">
                {channels.map((ch) => {
                  const picked = selectedSlugs.includes(ch.slug);
                  return (
                    <button
                      key={ch.id}
                      type="button"
                      onClick={() =>
                        setSelectedSlugs((prev) =>
                          picked ? prev.filter((s) => s !== ch.slug) : [...prev, ch.slug]
                        )
                      }
                      className={`px-2 py-1 rounded-lg text-[11.5px] border transition-colors cursor-pointer ${
                        picked
                          ? "bg-indigo-500/20 border-indigo-500/45 text-indigo-300"
                          : "bg-[var(--loom-bg)] border-[var(--loom-border)] text-[var(--loom-text-secondary)]"
                      }`}
                    >
                      {ch.name}
                    </button>
                  );
                })}
              </div>
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                {notifierType === "telegram"
                  ? "Telegram Chat ID（留空使用系统设置）"
                  : notifierType === "email"
                    ? "收件邮箱（留空使用系统设置）"
                    : "Webhook URL（留空使用系统设置）"}
              </label>
              <input
                value={targetEndpoint}
                onChange={(e) => setTargetEndpoint(e.target.value)}
                placeholder={
                  notifierType === "telegram"
                    ? "-100123456789"
                    : notifierType === "email"
                      ? "920861971@qq.com"
                      : "https://open.feishu.cn/open-apis/bot/v2/hook/..."
                }
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
            <p className="text-[11px] text-[var(--loom-text-muted)]">
              当前已有 {channels.length} 个活跃频道，默认全频道聚合推送。
            </p>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="px-4 py-2 rounded-xl border border-[var(--loom-border)] text-[13px] text-[var(--loom-text-secondary)] cursor-pointer"
              >
                取消
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[13px] font-medium cursor-pointer"
              >
                保存规则
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
