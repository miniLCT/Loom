from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Channel, Enrichment, Item, Source, UserAction
from app.schemas import (
    EnrichmentOut,
    ItemListOut,
    ItemOut,
    MarkAllReadOut,
    SemanticSearchHitOut,
    UserActionOut,
    UserActionUpdate,
)
from app.services.affinity import affinity_service
from app.services.ingestion import ingestion_service
from app.services.semantic import rank_semantic_matches

router = APIRouter(prefix="/items", tags=["items"])


def _to_item_out(
    item: Item,
    source: Source,
    channel: Channel,
    enrichment: Enrichment | None,
    action: UserAction | None,
    cluster_count: int = 1,
) -> ItemOut:
    return ItemOut(
        id=item.id,
        source_id=source.id,
        source_name=source.name,
        adapter_type=source.adapter_type,
        channel_id=channel.id,
        channel_slug=channel.slug,
        channel_name=channel.name,
        channel_color=channel.color,
        canonical_url=item.canonical_url,
        title=item.title,
        raw_content=item.raw_content,
        author=item.author,
        published_at=item.published_at,
        fetched_at=item.fetched_at,
        weave_status=item.weave_status,
        extra_meta=item.extra_meta or {},
        cluster_count=cluster_count,
        enrichment=EnrichmentOut.model_validate(enrichment) if enrichment else None,
        user_action=UserActionOut.model_validate(action) if action else UserActionOut(),
    )


@router.get("", response_model=ItemListOut)
async def list_items(
    channel_slug: str | None = None,
    mode_group: str | None = Query(default=None, pattern=r"^(focus|leisure)$"),
    min_score: int = Query(default=0, ge=0, le=100),
    bookmarked_only: bool = False,
    unread_only: bool = False,
    q: str | None = None,
    sort: str = Query(default="signal", pattern=r"^(signal|latest|personalized)$"),
    limit: int = Query(default=40, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> ItemListOut:
    base = (
        select(Item, Source, Channel, Enrichment, UserAction)
        .join(Source, Source.id == Item.source_id)
        .join(Channel, Channel.id == Item.channel_id)
        .outerjoin(Enrichment, Enrichment.item_id == Item.id)
        .outerjoin(UserAction, UserAction.item_id == Item.id)
    )

    if channel_slug:
        base = base.where(Channel.slug == channel_slug)
    if mode_group:
        base = base.where(Channel.mode_group == mode_group)
    if min_score > 0:
        base = base.where(Enrichment.signal_score >= min_score)
    if bookmarked_only:
        base = base.where(UserAction.is_bookmarked.is_(True))
    if unread_only:
        base = base.where((UserAction.is_read.is_(False)) | (UserAction.id.is_(None)))
    if q and q.strip():
        like_term = f"%{q.strip()}%"
        base = base.where(
            or_(
                Item.title.ilike(like_term),
                Item.raw_content.ilike(like_term),
                Enrichment.title_zh.ilike(like_term),
                Enrichment.tldr.ilike(like_term),
            )
        )

    count_stmt = select(func.count()).select_from(base.subquery())
    total = int((await db.execute(count_stmt)).scalar() or 0)

    if sort == "latest":
        base = base.order_by(desc(Item.published_at))
        rows = (await db.execute(base.offset(offset).limit(limit))).all()
    elif sort == "personalized":
        profile = await affinity_service.compute_profile(db)
        candidate_rows = (
            await db.execute(base.order_by(desc(Item.published_at)).limit(250))
        ).all()
        candidate_rows.sort(
            key=lambda r: (
                affinity_service.personalized_score(
                    r[3].signal_score if r[3] else 65,
                    (r[3].tags if r[3] else []) or [],
                    r[1].name,
                    profile,
                ),
                r[0].published_at,
            ),
            reverse=True,
        )
        rows = candidate_rows[offset : offset + limit]
    else:
        base = base.order_by(desc(Enrichment.signal_score), desc(Item.published_at))
        rows = (await db.execute(base.offset(offset).limit(limit))).all()

    # Cluster counts for visible keys
    cluster_keys = [r[0].cluster_key for r in rows if r[0].cluster_key]
    cluster_map: dict[str, int] = {}
    if cluster_keys:
        c_rows = (
            await db.execute(
                select(Item.cluster_key, func.count(Item.id))
                .where(Item.cluster_key.in_(cluster_keys))
                .group_by(Item.cluster_key)
            )
        ).all()
        cluster_map = {str(k): int(v) for k, v in c_rows if k}

    items_out = [
        _to_item_out(
            item,
            source,
            channel,
            enrichment,
            action,
            cluster_count=cluster_map.get(item.cluster_key or "", 1),
        )
        for item, source, channel, enrichment, action in rows
    ]

    return ItemListOut(items=items_out, total=total, has_more=(offset + len(items_out)) < total)


@router.post("/mark-all-read", response_model=MarkAllReadOut)
async def mark_all_read(
    channel_slug: str | None = None, db: AsyncSession = Depends(get_db)
) -> MarkAllReadOut:
    stmt = (
        select(Item.id, UserAction)
        .join(Channel, Channel.id == Item.channel_id)
        .outerjoin(UserAction, UserAction.item_id == Item.id)
        .where((UserAction.is_read.is_(False)) | (UserAction.id.is_(None)))
    )
    if channel_slug:
        stmt = stmt.where(Channel.slug == channel_slug)

    rows = (await db.execute(stmt)).all()
    for item_id, action in rows:
        if action:
            action.is_read = True
        else:
            db.add(UserAction(item_id=item_id, is_read=True))
    await db.commit()
    return MarkAllReadOut(updated_count=len(rows))


@router.post("/reweave-recent", response_model=MarkAllReadOut)
async def reweave_recent_items(
    limit: int = Query(default=8, ge=1, le=20), db: AsyncSession = Depends(get_db)
) -> MarkAllReadOut:
    count = await ingestion_service.reweave_recent(db, limit=limit)
    return MarkAllReadOut(updated_count=count)


@router.post("/{item_id}/reweave", response_model=ItemOut)
async def reweave_item(item_id: str, db: AsyncSession = Depends(get_db)) -> ItemOut:
    try:
        await ingestion_service.reweave_item(db, item_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return await get_item(item_id, db)


@router.get("/{item_id}/related", response_model=list[SemanticSearchHitOut])
async def get_related_items(
    item_id: str,
    limit: int = Query(default=5, ge=1, le=10),
    db: AsyncSession = Depends(get_db),
) -> list[SemanticSearchHitOut]:
    target = (
        await db.execute(
            select(Item, Enrichment)
            .outerjoin(Enrichment, Enrichment.item_id == Item.id)
            .where(Item.id == item_id)
        )
    ).one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Item not found")

    t_item, t_enrich = target
    query_text = " ".join(
        [
            t_item.title or "",
            (t_enrich.title_zh if t_enrich else "") or "",
            (t_enrich.tldr if t_enrich else "") or "",
            " ".join((t_enrich.tags if t_enrich else []) or []),
        ]
    )

    candidates = (
        await db.execute(
            select(Item, Source, Channel, Enrichment, UserAction)
            .join(Source, Source.id == Item.source_id)
            .join(Channel, Channel.id == Item.channel_id)
            .outerjoin(Enrichment, Enrichment.item_id == Item.id)
            .outerjoin(UserAction, UserAction.item_id == Item.id)
            .where(Item.id != item_id)
            .order_by(desc(Item.published_at))
            .limit(200)
        )
    ).all()

    by_id = {}
    corpus = []
    for row in candidates:
        it, src, ch, enr, act = row
        by_id[it.id] = row
        txt = " ".join(
            [
                it.title or "",
                (enr.title_zh if enr else "") or "",
                (enr.tldr if enr else "") or "",
                " ".join((enr.tags if enr else []) or []),
            ]
        )
        corpus.append((it.id, txt))

    ranked = rank_semantic_matches(query_text, corpus, min_score=0.12, limit=limit)
    return [
        SemanticSearchHitOut(similarity=sim, item=_to_item_out(*by_id[rid]))
        for rid, sim in ranked
        if rid in by_id
    ]


@router.get("/{item_id}", response_model=ItemOut)
async def get_item(item_id: str, db: AsyncSession = Depends(get_db)) -> ItemOut:
    row = (
        await db.execute(
            select(Item, Source, Channel, Enrichment, UserAction)
            .join(Source, Source.id == Item.source_id)
            .join(Channel, Channel.id == Item.channel_id)
            .outerjoin(Enrichment, Enrichment.item_id == Item.id)
            .outerjoin(UserAction, UserAction.item_id == Item.id)
            .where(Item.id == item_id)
        )
    ).one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Item not found")
    return _to_item_out(*row)


@router.patch("/{item_id}/action", response_model=UserActionOut)
async def update_item_action(
    item_id: str, payload: UserActionUpdate, db: AsyncSession = Depends(get_db)
) -> UserActionOut:
    item = (await db.execute(select(Item).where(Item.id == item_id))).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    action = (
        await db.execute(select(UserAction).where(UserAction.item_id == item_id))
    ).scalar_one_or_none()
    if not action:
        action = UserAction(item_id=item_id)
        db.add(action)

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(action, k, v)

    await db.commit()
    await db.refresh(action)
    return UserActionOut.model_validate(action)
