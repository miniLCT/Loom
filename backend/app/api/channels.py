from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Channel, Item, Source, UserAction
from app.schemas import ChannelCreate, ChannelOut, ChannelUpdate

router = APIRouter(prefix="/channels", tags=["channels"])


@router.get("", response_model=list[ChannelOut])
async def list_channels(db: AsyncSession = Depends(get_db)) -> list[ChannelOut]:
    channels = (
        await db.execute(select(Channel).order_by(Channel.sort_order.asc(), Channel.created_at.asc()))
    ).scalars().all()

    src_counts = dict(
        (await db.execute(select(Source.channel_id, func.count(Source.id)).group_by(Source.channel_id))).all()
    )
    item_counts = dict(
        (await db.execute(select(Item.channel_id, func.count(Item.id)).group_by(Item.channel_id))).all()
    )
    unread_counts = dict(
        (
            await db.execute(
                select(Item.channel_id, func.count(Item.id))
                .outerjoin(UserAction, UserAction.item_id == Item.id)
                .where((UserAction.is_read.is_(False)) | (UserAction.id.is_(None)))
                .group_by(Item.channel_id)
            )
        ).all()
    )

    out: list[ChannelOut] = []
    for ch in channels:
        out.append(
            ChannelOut(
                id=ch.id,
                slug=ch.slug,
                name=ch.name,
                description=ch.description,
                color=ch.color,
                icon=ch.icon,
                mode_group=ch.mode_group,
                sort_order=ch.sort_order,
                is_active=ch.is_active,
                source_count=int(src_counts.get(ch.id, 0)),
                unread_count=int(unread_counts.get(ch.id, 0)),
                total_items=int(item_counts.get(ch.id, 0)),
            )
        )
    return out


@router.post("", response_model=ChannelOut, status_code=status.HTTP_201_CREATED)
async def create_channel(payload: ChannelCreate, db: AsyncSession = Depends(get_db)) -> ChannelOut:
    existing = (await db.execute(select(Channel).where(Channel.slug == payload.slug))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Channel slug '{payload.slug}' already exists")

    ch = Channel(**payload.model_dump())
    db.add(ch)
    await db.commit()
    await db.refresh(ch)
    return ChannelOut(
        id=ch.id,
        slug=ch.slug,
        name=ch.name,
        description=ch.description,
        color=ch.color,
        icon=ch.icon,
        mode_group=ch.mode_group,
        sort_order=ch.sort_order,
        is_active=ch.is_active,
    )


@router.patch("/{channel_id}", response_model=ChannelOut)
async def update_channel(
    channel_id: str, payload: ChannelUpdate, db: AsyncSession = Depends(get_db)
) -> ChannelOut:
    ch = (await db.execute(select(Channel).where(Channel.id == channel_id))).scalar_one_or_none()
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(ch, k, v)
    await db.commit()
    await db.refresh(ch)
    return ChannelOut(
        id=ch.id,
        slug=ch.slug,
        name=ch.name,
        description=ch.description,
        color=ch.color,
        icon=ch.icon,
        mode_group=ch.mode_group,
        sort_order=ch.sort_order,
        is_active=ch.is_active,
    )


@router.delete("/{channel_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_channel(channel_id: str, db: AsyncSession = Depends(get_db)) -> None:
    ch = (await db.execute(select(Channel).where(Channel.id == channel_id))).scalar_one_or_none()
    if not ch:
        raise HTTPException(status_code=404, detail="Channel not found")
    await db.delete(ch)
    await db.commit()
