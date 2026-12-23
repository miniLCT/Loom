from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.items import _to_item_out
from app.database import get_db
from app.models import Channel, Enrichment, Item, Source, UserAction
from app.schemas import (
    AffinityProfileOut,
    SemanticSearchHitOut,
    WeeklyMarkdownOut,
)
from app.services.affinity import affinity_service
from app.services.semantic import rank_semantic_matches
from app.services.weekly_export import build_weekly_markdown

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/profile", response_model=AffinityProfileOut)
async def get_affinity_profile(db: AsyncSession = Depends(get_db)) -> AffinityProfileOut:
    profile = await affinity_service.compute_profile(db)
    return AffinityProfileOut(
        interactions=profile["interactions"],
        top_tags=profile["top_tags"],
        muted_tags=profile["muted_tags"],
        top_sources=profile["top_sources"],
        channel_affinity=profile["channel_affinity"],
        prompt_context=profile["prompt_context"],
    )


@router.get("/search", response_model=list[SemanticSearchHitOut])
async def semantic_search_items(
    q: str = Query(..., min_length=1, max_length=200),
    limit: int = Query(default=12, ge=1, le=30),
    db: AsyncSession = Depends(get_db),
) -> list[SemanticSearchHitOut]:
    rows = (
        await db.execute(
            select(Item, Source, Channel, Enrichment, UserAction)
            .join(Source, Source.id == Item.source_id)
            .join(Channel, Channel.id == Item.channel_id)
            .outerjoin(Enrichment, Enrichment.item_id == Item.id)
            .outerjoin(UserAction, UserAction.item_id == Item.id)
            .order_by(desc(Item.published_at))
            .limit(400)
        )
    ).all()

    by_id = {}
    corpus: list[tuple[str, str]] = []
    for row in rows:
        item, source, channel, enrichment, action = row
        by_id[item.id] = row
        doc_text = " ".join(
            [
                item.title or "",
                (enrichment.title_zh if enrichment else "") or "",
                (enrichment.tldr if enrichment else "") or "",
                " ".join((enrichment.tags if enrichment else []) or []),
                (enrichment.cross_domain_insight if enrichment else "") or "",
                (action.personal_note if action else "") or "",
                channel.name or "",
                source.name or "",
            ]
        )
        corpus.append((item.id, doc_text))

    ranked = rank_semantic_matches(q, corpus, min_score=0.05, limit=limit)
    return [
        SemanticSearchHitOut(
            similarity=sim,
            item=_to_item_out(*by_id[item_id]),
        )
        for item_id, sim in ranked
        if item_id in by_id
    ]


@router.get("/weekly-markdown", response_model=WeeklyMarkdownOut)
async def export_weekly_markdown(
    days: int = Query(default=7, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
) -> WeeklyMarkdownOut:
    data = await build_weekly_markdown(db, days=days)
    return WeeklyMarkdownOut(**data)
