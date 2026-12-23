from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import PushLog, PushRule
from app.schemas import (
    PushLogOut,
    PushPreviewOut,
    PushRuleCreate,
    PushRuleOut,
    PushRuleUpdate,
)
from app.services.push import push_service

router = APIRouter(prefix="/push-rules", tags=["push"])


@router.get("", response_model=list[PushRuleOut])
async def list_push_rules(db: AsyncSession = Depends(get_db)) -> list[PushRuleOut]:
    rules = (await db.execute(select(PushRule).order_by(PushRule.created_at.asc()))).scalars().all()
    return [PushRuleOut.model_validate(r) for r in rules]


@router.post("", response_model=PushRuleOut, status_code=status.HTTP_201_CREATED)
async def create_push_rule(
    payload: PushRuleCreate, db: AsyncSession = Depends(get_db)
) -> PushRuleOut:
    rule = PushRule(**payload.model_dump())
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return PushRuleOut.model_validate(rule)


@router.patch("/{rule_id}", response_model=PushRuleOut)
async def update_push_rule(
    rule_id: str, payload: PushRuleUpdate, db: AsyncSession = Depends(get_db)
) -> PushRuleOut:
    rule = (await db.execute(select(PushRule).where(PushRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Push rule not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rule, k, v)
    await db.commit()
    await db.refresh(rule)
    return PushRuleOut.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_push_rule(rule_id: str, db: AsyncSession = Depends(get_db)) -> None:
    rule = (await db.execute(select(PushRule).where(PushRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Push rule not found")
    await db.delete(rule)
    await db.commit()


@router.get("/{rule_id}/preview", response_model=PushPreviewOut)
async def preview_push_rule(rule_id: str, db: AsyncSession = Depends(get_db)) -> PushPreviewOut:
    rule = (await db.execute(select(PushRule).where(PushRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Push rule not found")
    preview = await push_service.build_preview(db, rule)
    return PushPreviewOut(**preview)


@router.post("/{rule_id}/test", response_model=PushLogOut)
async def trigger_push_rule(
    rule_id: str, dry_run: bool = False, db: AsyncSession = Depends(get_db)
) -> PushLogOut:
    rule = (await db.execute(select(PushRule).where(PushRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Push rule not found")
    log = await push_service.execute_rule(db, rule, dry_run=dry_run)
    return PushLogOut.model_validate(log)


@router.get("/logs/recent", response_model=list[PushLogOut])
async def recent_push_logs(db: AsyncSession = Depends(get_db)) -> list[PushLogOut]:
    logs = (
        await db.execute(select(PushLog).order_by(desc(PushLog.sent_at)).limit(20))
    ).scalars().all()
    return [PushLogOut.model_validate(lg) for lg in logs]
