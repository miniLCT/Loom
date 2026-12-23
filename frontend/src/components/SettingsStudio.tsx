"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Cpu,
  Mail,
  RefreshCw,
  Save,
  Send,
  Sparkles,
  Wifi,
  XCircle,
} from "lucide-react";
import { api } from "@/lib/api";
import type { LLMTestResult, RuntimeSettings } from "@/lib/types";

interface SettingsStudioProps {
  onUpdated: () => Promise<void>;
}

const LLM_PRESETS = [
  {
    label: "Gemini 2.5 Flash",
    baseUrl: "https://generativelanguage.googleapis.com/v1beta/openai/",
    model: "gemini-2.5-flash",
  },
  {
    label: "DeepSeek V3",
    baseUrl: "https://api.deepseek.com/v1",
    model: "deepseek-chat",
  },
  {
    label: "OpenAI GPT-4o-mini",
    baseUrl: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
  },
  {
    label: "本地 Ollama",
    baseUrl: "http://localhost:11434/v1",
    model: "qwen2.5:14b",
  },
];

export function SettingsStudio({ onUpdated }: SettingsStudioProps) {
  const [cfg, setCfg] = useState<RuntimeSettings | null>(null);
  const [llmBaseUrl, setLlmBaseUrl] = useState("");
  const [llmApiKey, setLlmApiKey] = useState("");
  const [llmModel, setLlmModel] = useState("");
  const [customPrompt, setCustomPrompt] = useState("");

  const [feishuUrl, setFeishuUrl] = useState("");
  const [tgToken, setTgToken] = useState("");
  const [tgChatId, setTgChatId] = useState("");
  const [smtpHost, setSmtpHost] = useState("");
  const [smtpPort, setSmtpPort] = useState(465);
  const [smtpUser, setSmtpUser] = useState("");
  const [smtpPassword, setSmtpPassword] = useState("");
  const [smtpTo, setSmtpTo] = useState("");

  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [reweaving, setReweaving] = useState(false);
  const [testResult, setTestResult] = useState<LLMTestResult | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = async () => {
    const data = await api.getSettings();
    setCfg(data);
    setLlmBaseUrl(data.llm_base_url);
    setLlmModel(data.llm_model);
    setCustomPrompt(data.custom_focus_prompt);
    setFeishuUrl(data.feishu_webhook_url);
    setTgChatId(data.telegram_chat_id);
    setSmtpHost(data.smtp_host);
    setSmtpPort(data.smtp_port || 465);
    setSmtpUser(data.smtp_user);
    setSmtpTo(data.smtp_to);
  };

  useEffect(() => {
    load();
  }, []);

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 4500);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        llm_base_url: llmBaseUrl.trim(),
        llm_model: llmModel.trim(),
        custom_focus_prompt: customPrompt.trim(),
        feishu_webhook_url: feishuUrl.trim(),
        telegram_chat_id: tgChatId.trim(),
        smtp_host: smtpHost.trim(),
        smtp_port: Number(smtpPort) || 465,
        smtp_user: smtpUser.trim(),
        smtp_to: smtpTo.trim(),
      };
      if (llmApiKey.trim()) payload.llm_api_key = llmApiKey.trim();
      if (tgToken.trim()) payload.telegram_bot_token = tgToken.trim();
      if (smtpPassword.trim()) payload.smtp_password = smtpPassword.trim();

      const saved = await api.updateSettings(payload);
      setCfg(saved);
      setLlmApiKey("");
      setTgToken("");
      setSmtpPassword("");
      await onUpdated();
      flash("配置已即时生效（已持久化至数据库，无需重启后端服务）");
    } catch (err) {
      flash(`保存失败：${(err as Error).message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleTestLLM = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.testLLM();
      setTestResult(res);
    } finally {
      setTesting(false);
    }
  };

  const handleReweaveRecent = async () => {
    setReweaving(true);
    try {
      const res = await api.reweaveRecent(8);
      await onUpdated();
      flash(`已使用当前引擎重新深度编织最近 ${res.updated_count} 条情报与今日晨报`);
    } catch (err) {
      flash(`批量重织失败：${(err as Error).message}`);
    } finally {
      setReweaving(false);
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-[20px] font-semibold tracking-tight text-[var(--loom-text)]">
            引擎与推送配置中心 · Settings
          </h1>
          <p className="text-[13px] text-[var(--loom-text-muted)] mt-0.5">
            支持热更新配置，无需修改 .env 或重启服务。填入 API Key 后即可开启全量 AI 深度摘要与跨界推演。
          </p>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[13px] font-medium transition-colors cursor-pointer disabled:opacity-50"
        >
          <Save className="w-3.5 h-3.5" />
          {saving ? "保存中..." : "保存配置"}
        </button>
      </div>

      {notice && (
        <div className="rounded-xl border border-indigo-500/35 bg-indigo-500/10 px-4 py-2.5 text-[13px] text-indigo-300">
          {notice}
        </div>
      )}

      {/* AI Weave Engine Card */}
      <section className="rounded-2xl border border-[var(--loom-border-strong)] bg-[var(--loom-surface)] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <h2 className="text-[15px] font-semibold text-[var(--loom-text)]">AI Weave 编织引擎</h2>
            <span
              className={`text-[11px] font-mono-num px-2 py-0.5 rounded-full border ${
                cfg?.llm_enabled
                  ? "bg-emerald-500/12 text-emerald-400 border-emerald-500/30"
                  : "bg-amber-500/12 text-amber-400 border-amber-500/25"
              }`}
            >
              {cfg?.llm_enabled ? "真实 LLM 已激活" : "当前为启发式降级模式"}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleTestLLM}
              disabled={testing}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[var(--loom-border-strong)] text-[12px] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
            >
              <Wifi className={`w-3.5 h-3.5 ${testing ? "animate-pulse text-indigo-400" : ""}`} />
              {testing ? "测试中..." : "测试连通性"}
            </button>
            <button
              type="button"
              onClick={handleReweaveRecent}
              disabled={reweaving}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-500/15 border border-indigo-500/30 text-[12px] text-indigo-300 hover:bg-indigo-500/25 transition-colors cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${reweaving ? "animate-spin" : ""}`} />
              {reweaving ? "重织中..." : "重织最近 8 条"}
            </button>
          </div>
        </div>

        {/* Provider Presets */}
        <div className="space-y-1.5">
          <p className="text-[11.5px] text-[var(--loom-text-muted)]">快捷模型预设（OpenAI 兼容协议）：</p>
          <div className="flex flex-wrap gap-2">
            {LLM_PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => {
                  setLlmBaseUrl(p.baseUrl);
                  setLlmModel(p.model);
                }}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-[var(--loom-border)] bg-[var(--loom-elevated)] hover:border-indigo-500/40 text-[12px] text-[var(--loom-text-secondary)] hover:text-[var(--loom-text)] transition-colors cursor-pointer"
              >
                <Sparkles className="w-3 h-3 text-indigo-400" />
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
          <div className="md:col-span-2">
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
              API Base URL
            </label>
            <input
              value={llmBaseUrl}
              onChange={(e) => setLlmBaseUrl(e.target.value)}
              placeholder="https://api.openai.com/v1"
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] font-mono-num text-[var(--loom-text)]"
            />
          </div>
          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
              Model 名称
            </label>
            <input
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              placeholder="gemini-2.5-flash"
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] font-mono-num text-[var(--loom-text)]"
            />
          </div>
        </div>

        <div>
          <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
            API Key{" "}
            {cfg?.llm_api_key_masked && (
              <span className="font-mono-num text-[11px] text-emerald-400 ml-1">
                (已保存: {cfg.llm_api_key_masked}，留空则保持不变)
              </span>
            )}
          </label>
          <input
            type="password"
            value={llmApiKey}
            onChange={(e) => setLlmApiKey(e.target.value)}
            placeholder="填入新的 API Key（本地 Ollama 可填任意字符如 ollama）"
            className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] font-mono-num text-[var(--loom-text)]"
          />
        </div>

        <div>
          <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
            个人兴趣与降噪偏好 Prompt（实时注入 AI 评分与跨界推演）
          </label>
          <textarea
            rows={3}
            value={customPrompt}
            onChange={(e) => setCustomPrompt(e.target.value)}
            placeholder="例如：重点关注推理效率、美股算力股、以太坊/Solana 链上资金异动；过滤软文..."
            className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[13px] text-[var(--loom-text)]"
          />
        </div>

        {testResult && (
          <div
            className={`flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-[12.5px] border ${
              testResult.ok
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                : "bg-rose-500/10 border-rose-500/30 text-rose-300"
            }`}
          >
            {testResult.ok ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <XCircle className="w-4 h-4 shrink-0" />
            )}
            <span>{testResult.message}</span>
          </div>
        )}
      </section>

      {/* Default Push Credentials */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-5 space-y-3.5">
          <div className="flex items-center gap-2">
            <Send className="w-4 h-4 text-sky-400" />
            <h2 className="text-[14.5px] font-semibold text-[var(--loom-text)]">飞书 & Telegram 默认凭据</h2>
          </div>

          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
              飞书机器人 Webhook URL
            </label>
            <input
              value={feishuUrl}
              onChange={(e) => setFeishuUrl(e.target.value)}
              placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/..."
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                Telegram Bot Token{" "}
                {cfg?.telegram_bot_token_masked && (
                  <span className="text-emerald-400 text-[10.5px]">(已保存)</span>
                )}
              </label>
              <input
                type="password"
                value={tgToken}
                onChange={(e) => setTgToken(e.target.value)}
                placeholder="123456:ABC-DEF..."
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                Telegram Chat ID
              </label>
              <input
                value={tgChatId}
                onChange={(e) => setTgChatId(e.target.value)}
                placeholder="-100123456789"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
          </div>
        </section>

        <section className="rounded-2xl border border-[var(--loom-border)] bg-[var(--loom-surface)] p-5 space-y-3.5">
          <div className="flex items-center gap-2">
            <Mail className="w-4 h-4 text-amber-400" />
            <h2 className="text-[14.5px] font-semibold text-[var(--loom-text)]">HTML 邮件日报 (SMTP)</h2>
          </div>

          <div className="grid grid-cols-3 gap-2.5">
            <div className="col-span-2">
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                SMTP 服务器（QQ: smtp.qq.com）
              </label>
              <input
                value={smtpHost}
                onChange={(e) => setSmtpHost(e.target.value)}
                placeholder="smtp.qq.com"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">端口</label>
              <input
                type="number"
                value={smtpPort}
                onChange={(e) => setSmtpPort(Number(e.target.value))}
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">发件邮箱账号</label>
              <input
                value={smtpUser}
                onChange={(e) => setSmtpUser(e.target.value)}
                placeholder="your@qq.com"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
            <div>
              <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
                SMTP 授权码{" "}
                {cfg?.smtp_password_masked && (
                  <span className="text-emerald-400 text-[10.5px]">(已保存)</span>
                )}
              </label>
              <input
                type="password"
                value={smtpPassword}
                onChange={(e) => setSmtpPassword(e.target.value)}
                placeholder="邮箱客户端授权码"
                className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
              />
            </div>
          </div>

          <div>
            <label className="block text-[12px] text-[var(--loom-text-secondary)] mb-1">
              收件邮箱（留空则发给自己）
            </label>
            <input
              value={smtpTo}
              onChange={(e) => setSmtpTo(e.target.value)}
              placeholder="920861971@qq.com"
              className="w-full rounded-xl border border-[var(--loom-border-strong)] bg-[var(--loom-bg)] px-3 py-2 text-[12.5px] font-mono-num text-[var(--loom-text)]"
            />
          </div>
        </section>
      </div>
    </form>
  );
}
