from datetime import datetime, timezone
from typing import Any

import httpx
from dateutil import parser as date_parser

from app.adapters.base import BaseAdapter, FetchResponse, RawItem

HF_DAILY_PAPERS_API = "https://huggingface.co/api/daily_papers"


class HuggingFacePapersAdapter(BaseAdapter):
    adapter_type = "huggingface"
    description = "Hugging Face Daily Papers 社区精选 AI 论文"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        limit = int(config.get("limit", 12))

        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(
                HF_DAILY_PAPERS_API,
                headers={"User-Agent": "LoomBot/0.1"},
            )
            resp.raise_for_status()
            rows = resp.json()

        items: list[RawItem] = []
        for row in rows[:limit]:
            paper = row.get("paper") or {}
            paper_id = paper.get("id") or ""
            title = (row.get("title") or paper.get("title") or "").strip()
            if not paper_id or not title:
                continue

            summary = (row.get("summary") or paper.get("summary") or "").strip()
            upvotes = int(paper.get("upvotes") or 0)
            authors = ", ".join(
                a.get("name", "") for a in (paper.get("authors") or [])[:4] if a.get("name")
            )

            published_str = row.get("publishedAt") or paper.get("publishedAt")
            try:
                published_at = date_parser.parse(published_str).astimezone(timezone.utc)
            except Exception:
                published_at = datetime.now(timezone.utc)

            items.append(
                RawItem(
                    external_id=f"hf-paper-{paper_id}",
                    url=f"https://huggingface.co/papers/{paper_id}",
                    title=title,
                    content=summary[:2500],
                    author=authors,
                    published_at=published_at,
                    extra_meta={
                        "upvotes": upvotes,
                        "arxiv_id": paper_id,
                    },
                )
            )

        return FetchResponse(items=items)
