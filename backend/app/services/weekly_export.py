from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Enrichment, Item, Source, UserAction
from app.services.affinity import affinity_service


async def build_weekly_markdown(db: AsyncSession, *, days: int = 7) -> dict[str, Any]:
    """Generate an Obsidian/Notion-ready Markdown weekly knowledge review."""
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    date_end = now.strftime("%Y-%m-%d")
    date_start = since.strftime("%Y-%m-%d")

    stmt = (
        select(Item, Enrichment, Channel, Source, UserAction)
        .join(Channel, Channel.id == Item.channel_id)
        .join(Source, Source.id == Item.source_id)
        .outerjoin(Enrichment, Enrichment.item_id == Item.id)
        .outerjoin(UserAction, UserAction.item_id == Item.id)
        .where(Item.published_at >= since)
        .order_by(desc(Enrichment.signal_score), desc(Item.published_at))
        .limit(80)
    )
    rows = (await db.execute(stmt)).all()
    profile = await affinity_service.compute_profile(db)

    bookmarked_rows = []
    high_signal_by_channel: dict[str, list[tuple]] = defaultdict(list)

    for row in rows:
        item, enrichment, channel, source, action = row
        is_bm = bool(action and action.is_bookmarked)
        has_note = bool(action and (action.personal_note or "").strip())
        if is_bm or has_note:
            bookmarked_rows.append(row)
        score = enrichment.signal_score if enrichment else 60
        if score >= 80 and len(high_signal_by_channel[channel.name]) < 5:
            high_signal_by_channel[channel.name].append(row)

    top_tags = [t["tag"] for t in profile["top_tags"][:8]]
    lines: list[str] = [
        "---",
        f'title: "Loom 知识织锦周报 ({date_start} ~ {date_end})"',
        f"date: {date_end}",
        f"period_days: {days}",
        f"tags: [loom, weekly-review{', ' + ', '.join(top_tags[:5]) if top_tags else ''}]",
        "---",
        "",
        f"# 🧵 Loom 个人知识织锦周报（{date_start} ~ {date_end}）",
        "",
        f"> 统计周期：最近 {days} 天 · 精选高分信号 {sum(len(v) for v in high_signal_by_channel.values())} 条 · 个人收藏与笔记 {len(bookmarked_rows)} 条",
        "",
    ]

    if top_tags:
        lines.append("## 🎯 本期兴趣聚焦")
        lines.append(
            "、".join(f"`#{t['tag']}` (+{t['weight']})" for t in profile["top_tags"][:8])
        )
        lines.append("")

    if bookmarked_rows:
        lines.append("## 🔖 个人收藏与学习笔记")
        lines.append("")
        for item, enrichment, channel, source, action in bookmarked_rows:
            title = (enrichment.title_zh if enrichment else "") or item.title
            score = enrichment.signal_score if enrichment else 65
            lines.append(f"### [{title}]({item.canonical_url})")
            lines.append(f"- **频道 / 来源**：{channel.name} · {source.name} · 信号分 `{score}`")
            if enrichment and enrichment.tldr:
                lines.append(f"- **核心提炼**：{enrichment.tldr}")
            if enrichment and enrichment.cross_domain_insight:
                lines.append(f"- **跨界推演**：{enrichment.cross_domain_insight}")
            if action and (action.personal_note or "").strip():
                lines.append(f"- **我的笔记**：\n  > {action.personal_note.strip().replace(chr(10), chr(10) + '  > ')}")
            lines.append("")

    lines.append("## ⚡ 各频道高信噪比精选 (Signal ≥ 80)")
    lines.append("")
    if not high_signal_by_channel:
        lines.append("_本期暂无 ≥ 80 分条目，点击「立即织网」同步最新信号后再导出。_")
    else:
        for ch_name, ch_rows in high_signal_by_channel.items():
            lines.append(f"### {ch_name}")
            for item, enrichment, _, source, _ in ch_rows:
                title = (enrichment.title_zh if enrichment else "") or item.title
                score = enrichment.signal_score if enrichment else 65
                tldr = enrichment.tldr if enrichment else ""
                lines.append(f"- **[{score}] [{title}]({item.canonical_url})**（{source.name}）")
                if tldr:
                    lines.append(f"  {tldr}")
            lines.append("")

    markdown = "\n".join(lines).strip() + "\n"
    return {
        "filename": f"loom-weekly-{date_end}.md",
        "period_days": days,
        "bookmarked_count": len(bookmarked_rows),
        "high_signal_count": sum(len(v) for v in high_signal_by_channel.values()),
        "markdown": markdown,
    }
