from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import LLMTestOut, RuntimeSettingsOut, RuntimeSettingsUpdate
from app.services.runtime_settings import runtime_settings_service
from app.weave import weave_engine

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=RuntimeSettingsOut)
async def get_runtime_settings(db: AsyncSession = Depends(get_db)) -> RuntimeSettingsOut:
    cfg = await runtime_settings_service.load(db)
    return RuntimeSettingsOut(**runtime_settings_service.to_public_view(cfg))


@router.patch("", response_model=RuntimeSettingsOut)
async def update_runtime_settings(
    payload: RuntimeSettingsUpdate, db: AsyncSession = Depends(get_db)
) -> RuntimeSettingsOut:
    cfg = await runtime_settings_service.save(db, payload.model_dump(exclude_unset=True))
    return RuntimeSettingsOut(**runtime_settings_service.to_public_view(cfg))


@router.post("/test-llm", response_model=LLMTestOut)
async def test_llm_connection(db: AsyncSession = Depends(get_db)) -> LLMTestOut:
    await runtime_settings_service.load(db)
    result = await weave_engine.test_connection()
    return LLMTestOut(**result)
