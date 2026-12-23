from datetime import datetime, timezone
import re
from typing import Any

from bs4 import BeautifulSoup
import httpx

from app.adapters.base import BaseAdapter, FetchResponse, RawItem


class GitHubTrendingAdapter(BaseAdapter):
    adapter_type = "github_trending"
    description = "GitHub Trending 每日热门开源项目与 AI 工具趋势"

    async def fetch(
        self,
        config: dict[str, Any],
        *,
        etag: str | None = None,
        last_modified: str | None = None,
        timeout: int = 15,
    ) -> FetchResponse:
        language = (config.get("language") or "").strip().lower()
        since = (config.get("since") or "daily").strip().lower()
        limit = int(config.get("limit", 12))

        path = f"/{language}" if language else ""
        url = f"https://github.com/trending{path}?since={since}"

        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                )
            },
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            html = resp.text

        soup = BeautifulSoup(html, "html.parser")
        now = datetime.now(timezone.utc)
        day_key = now.strftime("%Y-%m-%d")
        items: list[RawItem] = []

        for article in soup.select("article.Box-row")[:limit]:
            h2_a = article.select_one("h2 a")
            if not h2_a or not h2_a.get("href"):
                continue
            repo_path = h2_a["href"].strip().lstrip("/")
            repo_url = f"https://github.com/{repo_path}"

            desc_el = article.select_one("p")
            desc = re.sub(r"\s+", " ", desc_el.get_text(" ", strip=True)) if desc_el else ""

            lang_el = article.select_one('[itemprop="programmingLanguage"]')
            prog_lang = lang_el.get_text(strip=True) if lang_el else "Unknown"

            stars_today_text = ""
            today_span = article.select_one("span.d-inline-block.float-sm-right")
            if today_span:
                stars_today_text = re.sub(r"\s+", " ", today_span.get_text(" ", strip=True))

            total_stars = 0
            star_link = article.select_one(f'a[href="/{repo_path}/stargazers"]')
            if star_link:
                num_str = re.sub(r"[^\d]", "", star_link.get_text(strip=True))
                total_stars = int(num_str) if num_str else 0

            stars_today = 0
            m = re.search(r"([\d,]+)", stars_today_text)
            if m:
                stars_today = int(m.group(1).replace(",", ""))

            title = f"[GitHub Trending] {repo_path} ({prog_lang}, +{stars_today} stars today)"
            content = (
                f"开源项目 {repo_path}（语言：{prog_lang}）登上 GitHub {since} 趋势榜，"
                f"今日新增 {stars_today} Stars，累计 {total_stars:,} Stars。"
                f"项目简介：{desc or '暂无简介'}"
            )

            items.append(
                RawItem(
                    external_id=f"gh-trending-{repo_path}-{day_key}",
                    url=f"{repo_url}?loom_trend={day_key}",
                    title=title,
                    content=content,
                    author=repo_path.split("/")[0],
                    published_at=now,
                    extra_meta={
                        "repo": repo_path,
                        "language": prog_lang,
                        "total_stars": total_stars,
                        "stars_today": stars_today,
                        "upvotes": stars_today,
                    },
                )
            )

        return FetchResponse(items=items)
