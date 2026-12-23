from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import DailyDigestOut, DigestHighlightOut
from app.services.digest import digest_service

router = APIRouter(prefix="/digest", tags=["digest"])


@router.get("/today", response_model=DailyDigestOut)
async def get_today_digest(
    refresh: bool = False, db: AsyncSession = Depends(get_db)
) -> DailyDigestOut:
    digest = await digest_service.get_or_generate_today(db, force_refresh=refresh)
    return DailyDigestOut(
        date_key=digest.date_key,
        headline=digest.headline,
        executive_summary=digest.executive_summary,
        highlights=[DigestHighlightOut(**h) for h in (digest.highlights or [])],
        cross_domain_thread=digest.cross_domain_thread,
        item_count=digest.item_count,
        llm_model=digest.llm_model,
        generated_at=digest.generated_at,
    )
