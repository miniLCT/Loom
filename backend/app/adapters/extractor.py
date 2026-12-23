import logging
import re

from bs4 import BeautifulSoup
import httpx

logger = logging.getLogger(__name__)

SKIP_DOMAINS = (
    "twitter.com",
    "x.com",
    "youtube.com",
    "youtu.be",
    "github.com",
    "arxiv.org",
    "huggingface.co",
    "defillama.com",
)


async def extract_article_text(url: str, *, timeout: int = 6, max_chars: int = 3200) -> str:
    """Lightweight full-text article extractor for short-summary RSS/HN links."""
    lower_url = url.lower()
    if any(dom in lower_url for dom in SKIP_DOMAINS) or lower_url.endswith(".pdf"):
        return ""

    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            },
        ) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                return ""
            ctype = resp.headers.get("content-type", "")
            if "html" not in ctype:
                return ""
            html = resp.text
    except Exception as exc:
        logger.debug("Article extraction skipped for %s: %s", url, exc)
        return ""

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "noscript", "svg", "form"]):
        tag.decompose()

    container = soup.find("article") or soup.find("main") or soup.body
    if not container:
        return ""

    paragraphs: list[str] = []
    for p in container.find_all(["p", "li"]):
        text = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
        if len(text) >= 28:
            paragraphs.append(text)
        if sum(len(x) for x in paragraphs) >= max_chars:
            break

    joined = "\n".join(paragraphs)
    return joined[:max_chars]
