from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Channel, Enrichment, Item, Source, UserAction


class AffinityService:
    """Zero-training dynamic personal interest profile derived from user votes, bookmarks, and notes."""

    async def compute_profile(self, db: AsyncSession) -> dict[str, Any]:
        stmt = (
            select(UserAction, Item, Enrichment, Source, Channel)
            .join(Item, Item.id == UserAction.item_id)
            .join(Source, Source.id == Item.source_id)
            .join(Channel, Channel.id == Item.channel_id)
            .outerjoin(Enrichment, Enrichment.item_id == Item.id)
        )
        rows = (await db.execute(stmt)).all()

        tag_scores: dict[str, float] = defaultdict(float)
        tag_counts: dict[str, int] = defaultdict(int)
        source_scores: dict[str, float] = defaultdict(float)
        channel_scores: dict[str, dict[str, Any]] = {}

        bookmarks = 0
        notes = 0
        upvotes = 0
        downvotes = 0
        reads = 0

        for action, item, enrichment, source, channel in rows:
            delta = 0.0
            if action.is_read:
                reads += 1
                delta += 0.4
            if action.is_bookmarked:
                bookmarks += 1
                delta += 3.0
            if (action.personal_note or "").strip():
                notes += 1
                delta += 4.0
            if action.interest_vote > 0:
                upvotes += 1
                delta += 3.5
            elif action.interest_vote < 0:
                downvotes += 1
                delta -= 4.0

            if delta == 0.0:
                continue

            source_scores[source.name] += delta
            ch_entry = channel_scores.setdefault(
                channel.slug,
                {
                    "slug": channel.slug,
                    "name": channel.name,
                    "color": channel.color,
                    "score": 0.0,
                    "interactions": 0,
                },
            )
            ch_entry["score"] += delta
            ch_entry["interactions"] += 1

            for tag in (enrichment.tags if enrichment else []) or []:
                tag_scores[tag] += delta
                tag_counts[tag] += 1

        top_tags = [
            {"tag": tag, "weight": round(score, 1), "count": tag_counts[tag]}
            for tag, score in sorted(tag_scores.items(), key=lambda kv: kv[1], reverse=True)
            if score > 0
        ][:12]

        muted_tags = [
            {"tag": tag, "weight": round(score, 1), "count": tag_counts[tag]}
            for tag, score in sorted(tag_scores.items(), key=lambda kv: kv[1])
            if score < 0
        ][:8]

        top_sources = [
            {"source_name": s, "weight": round(w, 1)}
            for s, w in sorted(source_scores.items(), key=lambda kv: kv[1], reverse=True)
            if w > 0
        ][:8]

        channels_ranked = sorted(
            (
                {**v, "score": round(v["score"], 1)}
                for v in channel_scores.values()
            ),
            key=lambda x: x["score"],
            reverse=True,
        )

        # Build concise context line that can dynamically steer LLM scoring
        prompt_parts = []
        if top_tags:
            prompt_parts.append("高偏好主题: " + ", ".join(t["tag"] for t in top_tags[:6]))
        if muted_tags:
            prompt_parts.append("低偏好过滤: " + ", ".join(t["tag"] for t in muted_tags[:4]))
        prompt_context = "；".join(prompt_parts)

        return {
            "interactions": {
                "reads": reads,
                "bookmarks": bookmarks,
                "notes": notes,
                "upvotes": upvotes,
                "downvotes": downvotes,
            },
            "top_tags": top_tags,
            "muted_tags": muted_tags,
            "top_sources": top_sources,
            "channel_affinity": channels_ranked,
            "tag_weight_map": {t: round(w, 2) for t, w in tag_scores.items()},
            "source_weight_map": {s: round(w, 2) for s, w in source_scores.items()},
            "prompt_context": prompt_context,
        }

    def personalized_score(
        self,
        base_score: int,
        tags: list[str],
        source_name: str,
        profile: dict[str, Any],
    ) -> int:
        tag_map: dict[str, float] = profile.get("tag_weight_map") or {}
        src_map: dict[str, float] = profile.get("source_weight_map") or {}

        boost = 0.0
        for t in tags or []:
            w = tag_map.get(t, 0.0)
            if w > 0:
                boost += min(3.5, w * 0.45)
            elif w < 0:
                boost += max(-5.0, w * 0.6)

        sw = src_map.get(source_name, 0.0)
        if sw > 0:
            boost += min(2.5, sw * 0.2)
        elif sw < 0:
            boost += max(-3.0, sw * 0.3)

        clamped_boost = max(-10.0, min(10.0, boost))
        return max(10, min(99, int(round(base_score + clamped_boost))))


affinity_service = AffinityService()
