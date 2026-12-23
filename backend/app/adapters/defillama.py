from datetime import datetime, timezone
from typing import Any

import httpx

from app.adapters.base import BaseAdapter, FetchResponse, RawItem

DEFILLAMA_PROTOCOLS_API = "https://api.llama.fi/protocols"


class DeFiLlamaAdapter(BaseAdapter):
    adapter_type = "defillama"
    description = "DeFiLlama 链上协议 TVL 异动监测"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        min_tvl = float(config.get("min_tvl_usd", 50_000_000))
        min_abs_change = float(config.get("min_abs_change_1d", 5.0))
        limit = int(config.get("limit", 8))

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(DEFILLAMA_PROTOCOLS_API, headers={"User-Agent": "LoomBot/0.1"})
            resp.raise_for_status()
            protocols = resp.json()

        movers: list[tuple[float, dict[str, Any]]] = []
        for p in protocols:
            tvl = p.get("tvl")
            change_1d = p.get("change_1d")
            if not isinstance(tvl, (int, float)) or not isinstance(change_1d, (int, float)):
                continue
            if tvl < min_tvl or abs(change_1d) < min_abs_change or abs(change_1d) > 500:
                continue
            movers.append((abs(change_1d), p))

        movers.sort(key=lambda pair: pair[0], reverse=True)
        now = datetime.now(timezone.utc)
        day_key = now.strftime("%Y-%m-%d")

        items: list[RawItem] = []
        for _, p in movers[:limit]:
            slug = p.get("slug") or p.get("name", "").lower().replace(" ", "-")
            name = p.get("name") or slug
            tvl = float(p.get("tvl", 0))
            c1d = float(p.get("change_1d", 0))
            c7d = p.get("change_7d")
            category = p.get("category") or "DeFi"
            chains = ", ".join((p.get("chains") or [])[:4])
            direction = "激增" if c1d > 0 else "回调"
            sign = "+" if c1d > 0 else ""

            tvl_str = f"${tvl / 1e9:.2f}B" if tvl >= 1e9 else f"${tvl / 1e6:.1f}M"
            c7d_str = f"{c7d:+.1f}%" if isinstance(c7d, (int, float)) else "N/A"

            title = f"[链上异动] {name} ({category}) 24h TVL {direction} {sign}{c1d:.1f}%，当前锁仓 {tvl_str}"
            content = (
                f"协议 {name}（赛道：{category}）在过去 24 小时内 TVL 变动 {sign}{c1d:.2f}%，"
                f"7 日变动 {c7d_str}，当前总锁仓量达到 {tvl_str}。主要部署链：{chains or 'Multi-chain'}。"
            )

            items.append(
                RawItem(
                    external_id=f"defillama-{slug}-{day_key}",
                    url=f"https://defillama.com/protocol/{slug}?loom_day={day_key}",
                    title=title,
                    content=content,
                    author="DeFiLlama On-Chain",
                    published_at=now,
                    extra_meta={
                        "protocol": name,
                        "tvl_usd": round(tvl, 2),
                        "change_1d": round(c1d, 2),
                        "category": category,
                    },
                )
            )

        return FetchResponse(items=items)
