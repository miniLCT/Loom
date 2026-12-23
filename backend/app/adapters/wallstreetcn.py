from datetime import datetime, timezone
from typing import Any

import httpx

from app.adapters.base import BaseAdapter, FetchResponse, RawItem, strip_html

WSC_LIVES_API = "https://api-one-wscn.awtmt.com/apiv1/content/lives"


class WallstreetCNAdapter(BaseAdapter):
    adapter_type = "wallstreetcn"
    description = "华尔街见闻 7×24 全球金融、宏观与科技快讯"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        channel = (config.get("channel") or "global-channel").strip()
        limit = int(config.get("limit", 12))
        min_score = int(config.get("min_importance", 1))

        params = {
            "channel": channel,
            "client": "pc",
            "limit": min(limit * 2, 30),
            "first_page": "true",
            "accept": "live,vip-live",
        }
        async with httpx.AsyncClient(
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
        ) as client:
            resp = await client.get(WSC_LIVES_API, params=params)
            resp.raise_for_status()
            payload = resp.json()

        rows = (payload.get("data") or {}).get("items") or []
        items: list[RawItem] = []

        for row in rows:
            importance = int(row.get("score") or 1)
            if importance < min_score:
                continue

            item_id = str(row.get("id") or "")
            raw_text = strip_html(row.get("content_text") or row.get("content") or "", max_chars=2000)
            title = (row.get("title") or "").strip()
            if not title:
                # Use first sentence of live flash as clean headline
                title = raw_text.split("。")[0][:90] if raw_text else ""
            if not item_id or not title:
                continue

            uri = (row.get("uri") or f"https://wallstreetcn.com/livenews/{item_id}").strip()
            ts = row.get("display_time")
            published_at = (
                datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)
            )

            items.append(
                RawItem(
                    external_id=f"wscn-{item_id}",
                    url=uri,
                    title=title,
                    content=raw_text,
                    author="华尔街见闻快讯",
                    published_at=published_at,
                    extra_meta={
                        "importance": importance,
                        "wscn_channel": channel,
                    },
                )
            )
            if len(items) >= limit:
                break

        return FetchResponse(items=items)
