from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote_plus

import feedparser
import httpx
from dateutil import parser as date_parser

from app.adapters.base import BaseAdapter, FetchResponse, RawItem, strip_html

ARXIV_API = "https://export.arxiv.org/api/query"


class ArxivAdapter(BaseAdapter):
    adapter_type = "arxiv"
    description = "arXiv 学术论文前沿抓取（LLM / Reasoning / Agent）"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        query = config.get("query") or "cat:cs.AI OR cat:cs.CL"
        max_results = int(config.get("max_results", 10))
        url = (
            f"{ARXIV_API}?search_query={quote_plus(query)}"
            f"&sortBy=submittedDate&sortOrder=descending&max_results={max_results}"
        )

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "LoomBot/0.1"})
            resp.raise_for_status()
            body = resp.text

        parsed = feedparser.parse(body)
        items: list[RawItem] = []

        for entry in parsed.entries:
            title = " ".join((entry.get("title") or "").split())
            link = (entry.get("link") or "").strip()
            if not title or not link:
                continue

            abstract = strip_html(entry.get("summary") or "", max_chars=2400)
            authors = ", ".join(a.get("name", "") for a in entry.get("authors", [])[:4])
            if len(entry.get("authors", [])) > 4:
                authors += " et al."

            published_str = entry.get("published") or entry.get("updated")
            try:
                published_at = date_parser.parse(published_str).astimezone(timezone.utc)
            except Exception:
                published_at = datetime.now(timezone.utc)

            categories = [t.get("term") for t in entry.get("tags", []) if t.get("term")]

            items.append(
                RawItem(
                    external_id=str(entry.get("id") or link)[:240],
                    url=link,
                    title=title,
                    content=abstract,
                    author=authors,
                    published_at=published_at,
                    extra_meta={
                        "categories": categories[:4],
                        "paper_type": "arxiv",
                    },
                )
            )

        return FetchResponse(items=items)
