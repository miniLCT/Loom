from datetime import datetime, timezone
from typing import Any

import httpx

from app.adapters.base import BaseAdapter, FetchResponse, RawItem, strip_html

BLOCKBEATS_API = "https://api.theblockbeats.info/v1/open-api/open-flash"


class BlockBeatsAdapter(BaseAdapter):
    adapter_type = "blockbeats"
    description = "律动 BlockBeats 加密货币与 Web3 中文一线快讯"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        limit = int(config.get("limit", 12))
        lang = (config.get("lang") or "cn").strip()

        async with httpx.AsyncClient(
            timeout=timeout,
            headers={"User-Agent": "LoomBot/0.2"},
        ) as client:
            resp = await client.get(
                BLOCKBEATS_API,
                params={"size": limit, "page": 1, "type": "push", "lang": lang},
            )
            resp.raise_for_status()
            payload = resp.json()

        data = payload.get("data") or {}
        rows = data.get("data") if isinstance(data, dict) else []
        items: list[RawItem] = []

        for row in rows[:limit]:
            fid = str(row.get("id") or "")
            title = strip_html(row.get("title") or "", max_chars=260)
            content = strip_html(row.get("content") or "", max_chars=2000)
            link = (row.get("link") or f"https://www.theblockbeats.info/flash/{fid}").strip()
            if not fid or not title:
                continue

            ts = row.get("create_time")
            try:
                published_at = datetime.fromtimestamp(int(ts), tz=timezone.utc)
            except Exception:
                published_at = datetime.now(timezone.utc)

            items.append(
                RawItem(
                    external_id=f"blockbeats-{fid}",
                    url=link,
                    title=title,
                    content=content,
                    author="律动 BlockBeats",
                    published_at=published_at,
                    extra_meta={"flash_id": fid},
                )
            )

        return FetchResponse(items=items)
