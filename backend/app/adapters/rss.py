from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import feedparser
import httpx
from dateutil import parser as date_parser

from app.adapters.base import BaseAdapter, FetchResponse, RawItem, strip_html


def _parse_entry_date(entry: Any) -> datetime:
    for field_name in ("published", "updated", "created"):
        val = entry.get(field_name)
        if not val:
            continue
        try:
            dt = parsedate_to_datetime(val)
            return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            try:
                dt = date_parser.parse(val)
                return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except Exception:
                continue
    return datetime.now(timezone.utc)


class RSSAdapter(BaseAdapter):
    adapter_type = "rss"
    description = "通用 RSS / Atom / RSSHub 订阅源解析器"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        url = config.get("url", "").strip()
        if not url:
            raise ValueError("RSS adapter requires 'url' in config")
        limit = int(config.get("limit", 12))

        headers: dict[str, str] = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        }
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 304:
                return FetchResponse(items=[], etag=etag, last_modified=last_modified, not_modified=True)
            resp.raise_for_status()
            body = resp.text
            new_etag = resp.headers.get("etag")
            new_modified = resp.headers.get("last-modified")

        parsed = feedparser.parse(body)
        items: list[RawItem] = []

        for entry in parsed.entries[:limit]:
            link = (entry.get("link") or "").strip()
            title = strip_html(entry.get("title") or "", max_chars=400)
            if not link or not title:
                continue

            raw_summary = ""
            if entry.get("content"):
                raw_summary = entry["content"][0].get("value", "")
            if not raw_summary:
                raw_summary = entry.get("summary") or entry.get("description") or ""

            content = strip_html(raw_summary, max_chars=2500)
            author = strip_html(entry.get("author") or "", max_chars=120)
            external_id = str(entry.get("id") or link)[:240]

            items.append(
                RawItem(
                    external_id=external_id,
                    url=link,
                    title=title,
                    content=content,
                    author=author,
                    published_at=_parse_entry_date(entry),
                    extra_meta={
                        "feed_title": parsed.feed.get("title", ""),
                    },
                )
            )

        return FetchResponse(items=items, etag=new_etag, last_modified=new_modified)
