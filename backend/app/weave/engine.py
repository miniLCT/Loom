from dataclasses import dataclass, field
import json
import logging
import math
import re
import time
from typing import Any

import httpx

from app.services.runtime_settings import runtime_settings_service

logger = logging.getLogger(__name__)


@dataclass
class WeaveOutput:
    title_zh: str
    tldr: str
    key_points: list[str] = field(default_factory=list)
    cross_domain_insight: str = ""
    signal_score: int = 70
    tags: list[str] = field(default_factory=list)
    sentiment: str = "neutral"
    reading_minutes: int = 3
    llm_model: str = "heuristic-v1"
    used_llm: bool = False


HIGH_SIGNAL_KEYWORDS: dict[str, tuple[int, str]] = {
    "reasoning": (10, "Reasoning"),
    "test-time": (10, "Test-Time Compute"),
    "reinforcement learning": (8, "RL"),
    "chain-of-thought": (9, "CoT"),
    "inference": (8, "Inference"),
    "benchmark": (6, "Benchmark"),
    "open source": (6, "Open Source"),
    "open-weights": (8, "Open Weights"),
    "agent": (6, "AI Agent"),
    "multimodal": (6, "Multimodal"),
    "transformer": (7, "Architecture"),
    "quantization": (7, "Efficiency"),
    "nvidia": (6, "Compute"),
    "gpu": (5, "Hardware"),
    "fed": (7, "Macro"),
    "interest rate": (7, "Macro"),
    "inflation": (6, "Macro"),
    "earnings": (6, "Earnings"),
    "etf": (7, "ETF"),
    "bitcoin": (6, "BTC"),
    "ethereum": (6, "ETH"),
    "solana": (5, "Solana"),
    "stablecoin": (7, "Stablecoin"),
    "defi": (6, "DeFi"),
    "tvl": (6, "On-Chain"),
    "zero-knowledge": (8, "ZK"),
    "rollup": (6, "L2"),
    "ski": (6, "Skiing"),
    "powder": (6, "Powder"),
    "snow": (5, "Outdoor"),
    "resort": (5, "Skiing"),
    "steam": (6, "Gaming"),
    "nintendo": (5, "Gaming"),
    "indie": (5, "Indie"),
    "rpg": (5, "Gaming"),
}

CROSS_DOMAIN_HINTS: dict[str, str] = {
    "ai-reasoning": "关注底层推理效率与模型能力边界变化，评估其对算力需求（金融芯片股）与开源生态（工程实践）的连锁效应。",
    "tech": "观察核心工程范式与基础设施演进，判断该技术趋势是否正在向 AI 开发栈或资本关注焦点迁移。",
    "finance": "跟踪流动性预期、科技资本开支与宏观利率变化，这些信号通常会同步传导至 AI 算力估值与加密风险资产。",
    "crypto": "观察链上资金流向与协议基本面变化，将其与宏观美元流动性及科技风险偏好交叉验证。",
    "gaming": "从交互体验、引擎技术与独立创意视角品鉴，看看哪些游戏设计或图形/AI 技术正引领下一代娱乐趋势。",
    "skiing": "记录雪场雪况、降雪窗口与装备测评亮点，为下一个雪季行程与选板做准备。",
}


def _extract_sentences(text: str, max_sentences: int = 3) -> list[str]:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return []
    parts = re.split(r"(?<=[。！？.!?])\s+", clean)
    result = [p.strip() for p in parts if len(p.strip()) >= 18]
    return result[:max_sentences]


def _extract_json_block(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        raw = raw[start : end + 1]
    return json.loads(raw)


class WeaveEngine:
    """AI intelligence pipeline with OpenAI-compatible LLM + resilient heuristic fallback."""

    def _llm_cfg(self) -> tuple[bool, str, str, str, str]:
        cfg = runtime_settings_service.get_cached()
        api_key = str(cfg.get("llm_api_key") or "").strip()
        base_url = str(cfg.get("llm_base_url") or "https://api.openai.com/v1").strip()
        model = str(cfg.get("llm_model") or "gpt-4o-mini").strip()
        focus = str(cfg.get("custom_focus_prompt") or "").strip()
        return bool(api_key), base_url, api_key, model, focus

    async def test_connection(self) -> dict[str, Any]:
        enabled, base_url, api_key, model, _ = self._llm_cfg()
        if not enabled:
            return {
                "ok": False,
                "model": model,
                "latency_ms": 0,
                "message": "尚未配置 LLM API Key（当前运行在内置启发式降级模式）",
            }
        endpoint = base_url.rstrip("/") + "/chat/completions"
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "max_tokens": 16,
                        "messages": [{"role": "user", "content": "Reply with OK"}],
                    },
                )
                resp.raise_for_status()
                reply = resp.json()["choices"][0]["message"]["content"].strip()
            ms = int((time.perf_counter() - t0) * 1000)
            return {"ok": True, "model": model, "latency_ms": ms, "message": f"连通成功 ({ms}ms)：{reply[:40]}"}
        except Exception as exc:
            ms = int((time.perf_counter() - t0) * 1000)
            return {"ok": False, "model": model, "latency_ms": ms, "message": f"连接失败：{exc}"}

    async def weave_item(
        self,
        *,
        title: str,
        content: str,
        channel_slug: str,
        channel_name: str,
        source_name: str,
        source_weight: float = 1.0,
        extra_meta: dict[str, Any] | None = None,
    ) -> WeaveOutput:
        enabled, base_url, api_key, model, focus = self._llm_cfg()
        if enabled:
            try:
                return await self._weave_with_llm(
                    title=title,
                    content=content,
                    channel_slug=channel_slug,
                    channel_name=channel_name,
                    source_name=source_name,
                    extra_meta=extra_meta or {},
                    base_url=base_url,
                    api_key=api_key,
                    model=model,
                    focus_prompt=focus,
                )
            except Exception as exc:
                logger.warning("LLM weave failed, falling back to heuristic: %s", exc)

        return self._weave_heuristic(
            title=title,
            content=content,
            channel_slug=channel_slug,
            source_name=source_name,
            source_weight=source_weight,
            extra_meta=extra_meta or {},
        )

    async def _weave_with_llm(
        self,
        *,
        title: str,
        content: str,
        channel_slug: str,
        channel_name: str,
        source_name: str,
        extra_meta: dict[str, Any],
        base_url: str,
        api_key: str,
        model: str,
        focus_prompt: str,
    ) -> WeaveOutput:
        endpoint = base_url.rstrip("/") + "/chat/completions"
        personal_hint = f"\n读者自定义关注偏好：{focus_prompt}\n" if focus_prompt else ""
        system_prompt = (
            "你是 Loom（织讯）的个人高信噪比情报编织引擎。你的读者关注科技、AI与推理、金融宏观、加密货币，"
            "也可能拓展至游戏与滑雪等个人兴趣。"
            + personal_hint
            + "请对给定资讯进行精准降噪与结构化提炼，严格输出 JSON 对象，包含字段：\n"
            '- "title_zh": 简洁有力的中文标题（若原文已是清晰中文可直接优化保留）\n'
            '- "tldr": 1-2 句高密度核心结论（中文，60-120字）\n'
            '- "key_points": 2-4 条结构化要点数组（中文，每条不超过 50 字）\n'
            '- "cross_domain_insight": 1 句跨界影响推演（分析它对 AI/科技/金融/Crypto 中其他维度的潜在关联，无强关联则写实用启发）\n'
            '- "signal_score": 0-100 整数（85+ 代表突破性/高价值 Alpha，70-84 值得关注，低于 60 为常规资讯或噪音）\n'
            '- "tags": 2-4 个简短英文或中文标签数组\n'
            '- "sentiment": 四选一 "breakthrough" | "bullish" | "neutral" | "cautious"\n'
            '- "reading_minutes": 预计精读分钟数整数 (1-15)'
        )
        user_payload = (
            f"频道: {channel_name} ({channel_slug})\n"
            f"来源: {source_name}\n"
            f"标题: {title}\n"
            f"附加指标: {json.dumps(extra_meta, ensure_ascii=False)}\n"
            f"正文摘要:\n{(content or '')[:2200]}"
        )

        async with httpx.AsyncClient(timeout=25) as client:
            resp = await client.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "temperature": 0.25,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_payload},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()

        raw_text = data["choices"][0]["message"]["content"]
        parsed = _extract_json_block(raw_text)

        score = max(10, min(99, int(parsed.get("signal_score", 72))))
        sentiment = str(parsed.get("sentiment", "neutral"))
        if sentiment not in {"breakthrough", "bullish", "neutral", "cautious"}:
            sentiment = "neutral"

        return WeaveOutput(
            title_zh=str(parsed.get("title_zh") or title)[:480],
            tldr=str(parsed.get("tldr") or "")[:600],
            key_points=[str(x)[:200] for x in (parsed.get("key_points") or [])][:4],
            cross_domain_insight=str(parsed.get("cross_domain_insight") or "")[:400],
            signal_score=score,
            tags=[str(t)[:32] for t in (parsed.get("tags") or [])][:4],
            sentiment=sentiment,
            reading_minutes=max(1, min(20, int(parsed.get("reading_minutes", 3)))),
            llm_model=model,
            used_llm=True,
        )

    def _weave_heuristic(
        self,
        *,
        title: str,
        content: str,
        channel_slug: str,
        source_name: str,
        source_weight: float,
        extra_meta: dict[str, Any],
    ) -> WeaveOutput:
        haystack = f"{title} {content}".lower()
        score = 62.0 * min(max(source_weight, 0.8), 1.35)
        tags: list[str] = []

        for kw, (bonus, tag) in HIGH_SIGNAL_KEYWORDS.items():
            if kw in haystack:
                score += bonus * 0.65
                if tag not in tags:
                    tags.append(tag)

        # Social/community signals boost
        hn_score = int(extra_meta.get("hn_score") or 0)
        if hn_score > 0:
            score += min(18, math.log10(hn_score + 1) * 7.5)
        upvotes = int(extra_meta.get("upvotes") or 0)
        if upvotes > 0:
            score += min(18, math.log10(upvotes + 1) * 8.5)
        change_1d = abs(float(extra_meta.get("change_1d") or 0))
        if change_1d >= 10:
            score += min(15, change_1d * 0.6)

        final_score = max(42, min(96, int(round(score))))
        if not tags:
            default_tags = {
                "ai-reasoning": ["AI", "Research"],
                "tech": ["Tech", "Engineering"],
                "finance": ["Markets", "Macro"],
                "crypto": ["Crypto", "Web3"],
            }
            tags = default_tags.get(channel_slug, [channel_slug.upper()])

        sentences = _extract_sentences(content, max_sentences=3)
        if sentences:
            tldr = sentences[0][:240]
            key_points = [s[:160] for s in sentences[:3]]
        else:
            tldr = f"来自 {source_name} 的精选动态：{title}"
            key_points = [f"核心主题：{title[:120]}"]

        sentiment = "neutral"
        if final_score >= 86:
            sentiment = "breakthrough"
        elif any(w in haystack for w in ("surge", "rally", "record", "激增", "突破", "launch", "release")):
            sentiment = "bullish"
        elif any(w in haystack for w in ("crash", "drop", "risk", "hack", "回调", "warning", "lawsuit")):
            sentiment = "cautious"

        word_count = len((content or "").split())
        reading_minutes = max(1, min(12, round(word_count / 180) + 1))

        return WeaveOutput(
            title_zh=title,
            tldr=tldr,
            key_points=key_points,
            cross_domain_insight=CROSS_DOMAIN_HINTS.get(
                channel_slug, "建议结合你关注的其他领域动态交叉阅读，记录核心启发。"
            ),
            signal_score=final_score,
            tags=tags[:4],
            sentiment=sentiment,
            reading_minutes=reading_minutes,
            llm_model="heuristic-v1",
            used_llm=False,
        )

    async def synthesize_daily_digest(
        self,
        date_key: str,
        top_items: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Synthesize a crisp cross-domain morning Tapestry digest."""
        if not top_items:
            return {
                "headline": f"{date_key} 今日织锦 · 静候信号",
                "executive_summary": "当前暂无足够的高分条目，点击右上角「立即织网」抓取最新全球前沿信号。",
                "highlights": [],
                "cross_domain_thread": "配置数据源并运行首次同步后，Loom 将自动为你编织跨领域每日简报。",
                "llm_model": "heuristic-v1",
            }

        highlights = [
            {
                "channel_slug": it["channel_slug"],
                "channel_name": it["channel_name"],
                "channel_color": it["channel_color"],
                "title": it["title_zh"] or it["title"],
                "summary": it["tldr"],
                "signal_score": it["signal_score"],
                "item_id": it["id"],
            }
            for it in top_items[:5]
        ]

        enabled, base_url, api_key, model, _ = self._llm_cfg()
        if enabled:
            try:
                endpoint = base_url.rstrip("/") + "/chat/completions"
                brief_input = "\n".join(
                    f"- [{h['channel_name']} | 信号分 {h['signal_score']}] {h['title']}：{h['summary']}"
                    for h in highlights
                )
                async with httpx.AsyncClient(timeout=25) as client:
                    resp = await client.post(
                        endpoint,
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": model,
                            "temperature": 0.3,
                            "messages": [
                                {
                                    "role": "system",
                                    "content": (
                                        "你是 Loom 每日织锦主编。根据今日高分信号输出严格 JSON："
                                        '{"headline": "15-24字精炼中文大标题", '
                                        '"executive_summary": "80-140字今日全局脉络总结", '
                                        '"cross_domain_thread": "60-100字跨领域主线洞察（串联AI/科技/金融/Crypto之间的隐性联系）"}'
                                    ),
                                },
                                {"role": "user", "content": f"日期: {date_key}\n今日核心信号:\n{brief_input}"},
                            ],
                        },
                    )
                    resp.raise_for_status()
                    parsed = _extract_json_block(resp.json()["choices"][0]["message"]["content"])
                    return {
                        "headline": str(parsed.get("headline") or f"{date_key} 今日织锦脉络"),
                        "executive_summary": str(parsed.get("executive_summary") or ""),
                        "highlights": highlights,
                        "cross_domain_thread": str(parsed.get("cross_domain_thread") or ""),
                        "llm_model": model,
                    }
            except Exception as exc:
                logger.warning("LLM digest synthesis failed, using heuristic: %s", exc)

        channels_seen = list(dict.fromkeys(h["channel_name"] for h in highlights))
        avg_score = round(sum(h["signal_score"] for h in highlights) / len(highlights))
        lead = highlights[0]
        return {
            "headline": f"{date_key} 织锦晨报 · {lead['title'][:26]}",
            "executive_summary": (
                f"今日共提炼出 {len(top_items)} 条高信噪比情报（精选均分 {avg_score}），"
                f"焦点集中在 {'、'.join(channels_seen)}。"
                f"头号信号来自「{lead['channel_name']}」：{lead['summary'][:95]}"
            ),
            "highlights": highlights,
            "cross_domain_thread": (
                "跨界脉络：AI 推理效率与开源模型进展持续牵引科技工程与算力资本预期，"
                "建议同步对照金融宏观流动性与链上风险偏好变化，捕捉高确定性趋势。"
            ),
            "llm_model": "heuristic-v1",
        }


weave_engine = WeaveEngine()
