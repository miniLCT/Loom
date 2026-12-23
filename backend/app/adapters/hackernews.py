import asyncio
from datetime import datetime, timezone
from typing import Any

import httpx

from app.adapters.base import BaseAdapter, FetchResponse, RawItem, strip_html

HN_BASE = "https://hacker-news.firebaseio.com/v0"


class HackerNewsAdapter(BaseAdapter):
    adapter_type = "hackernews"
    description = "Hacker News 官方 Firebase API 热门技术讨论"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        min_score = int(config.get("min_score", 100))
        limit = int(config.get("limit", 15))
        scan_count = min(limit * 3, 60)

        async with httpx.AsyncClient(timeout=timeout) as client:
            top_resp = await client.get(f"{HN_BASE}/topstories.json")
            top_resp.raise_for_status()
            story_ids: list[int] = top_resp.json()[:scan_count]

            sem = asyncio.Semaphore(8)

            async def get_story(sid: int) -> dict[str, Any] | None:
                async with sem:
                    try:
                        r = await client.get(f"{HN_BASE}/item/{sid}.json")
                        if r.status_code == 200:
                            return r.json()
                    except Exception:
                        return None
                return None

            stories = await asyncio.gather(*(get_story(sid) for sid in story_ids))

        items: list[RawItem] = []
        for story in stories:
            if not story or story.get("type") != "story" or story.get("dead") or story.get("deleted"):
                continue
            score = int(story.get("score") or 0)
            if score < min_score:
                continue

            sid = story["id"]
            title = (story.get("title") or "").strip()
            url = (story.get("url") or f"https://news.ycombinator.com/item?id={sid}").strip()
            comments = int(story.get("descendants") or 0)
            text = strip_html(story.get("text") or "", max_chars=2000)
            if not text:
                text = f"Hacker News 热门讨论 · 热度 {score} 分 · {comments} 条社区评论。"

            ts = story.get("time")
            published_at = (
                datetime.fromtimestamp(ts, tz=timezone.utc) if ts else datetime.now(timezone.utc)
            )

            items.append(
                RawItem(
                    external_id=f"hn-{sid}",
                    url=url,
                    title=title,
                    content=text,
                    author=str(story.get("by") or ""),
                    published_at=published_at,
                    extra_meta={
                        "hn_score": score,
                        "hn_comments": comments,
                        "hn_discussion": f"https://news.ycombinator.com/item?id={sid}",
                    },
                )
            )
            if len(items) >= limit:
                break

        return FetchResponse(items=items)
