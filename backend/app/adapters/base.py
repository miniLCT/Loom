from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from bs4 import BeautifulSoup


TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "fbclid",
    "gclid",
}


def canonicalize_url(url: str) -> str:
    """Normalize URL and strip common tracking query parameters."""
    parsed = urlparse(url.strip())
    clean_query = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if k.lower() not in TRACKING_PARAMS
    ]
    normalized = parsed._replace(
        scheme=(parsed.scheme or "https").lower(),
        netloc=parsed.netloc.lower(),
        query=urlencode(clean_query),
        fragment="",
    )
    return urlunparse(normalized).rstrip("/")


def strip_html(raw_html: str, max_chars: int = 3000) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


def compute_content_hash(title: str, canonical_url: str) -> str:
    basis = f"{title.strip().lower()}::{canonical_url.strip().lower()}"
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:32]


@dataclass
class RawItem:
    external_id: str
    url: str
    title: str
    content: str = ""
    author: str = ""
    published_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    extra_meta: dict[str, Any] = field(default_factory=dict)

    @property
    def canonical_url(self) -> str:
        return canonicalize_url(self.url)

    @property
    def content_hash(self) -> str:
        return compute_content_hash(self.title, self.canonical_url)


@dataclass
class FetchResponse:
    items: list[RawItem]
    etag: str | None = None
    last_modified: str | None = None
    not_modified: bool = False


class BaseAdapter(ABC):
    """Plugin interface for all Loom data sources ('Threads')."""

    adapter_type: str = ""
    description: str = ""

    @abstractmethod
    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        """Fetch raw items from external source."""
