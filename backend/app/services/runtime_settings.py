from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import AppSetting

RUNTIME_SETTINGS_KEY = "runtime_config"


def _mask_secret(val: str) -> str:
    s = (val or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "••••••••"
    return f"{s[:4]}••••{s[-4:]}"


class RuntimeSettingsService:
    """In-memory cached + DB persisted runtime configuration for LLM & push defaults."""

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}

    def _defaults(self) -> dict[str, Any]:
        return {
            "llm_base_url": settings.llm_base_url,
            "llm_api_key": settings.llm_api_key,
            "llm_model": settings.llm_model,
            "custom_focus_prompt": (
                "优先挖掘底层技术突破、推理效率提升、宏观流动性拐点与链上真实资金流向；"
                "过滤纯公关稿与情绪化标题党。"
            ),
            "telegram_bot_token": settings.telegram_bot_token,
            "telegram_chat_id": settings.telegram_chat_id,
            "feishu_webhook_url": settings.feishu_webhook_url,
            "smtp_host": "",
            "smtp_port": 465,
            "smtp_user": "",
            "smtp_password": "",
            "smtp_to": "",
        }

    async def load(self, db: AsyncSession) -> dict[str, Any]:
        merged = self._defaults()
        row = (
            await db.execute(select(AppSetting).where(AppSetting.key == RUNTIME_SETTINGS_KEY))
        ).scalar_one_or_none()
        if row and isinstance(row.value, dict):
            for k, v in row.value.items():
                if v is not None and v != "":
                    merged[k] = v
        self._cache = merged
        return dict(merged)

    def get_cached(self) -> dict[str, Any]:
        if not self._cache:
            return self._defaults()
        return dict(self._cache)

    async def save(self, db: AsyncSession, patch: dict[str, Any]) -> dict[str, Any]:
        current = await self.load(db)
        secret_fields = {"llm_api_key", "telegram_bot_token", "smtp_password"}
        for k, v in patch.items():
            if v is None:
                continue
            # Do not overwrite stored secrets with masked placeholder or empty string unless explicit clear
            if k in secret_fields:
                if isinstance(v, str) and ("••••" in v or v.strip() == ""):
                    continue
            current[k] = v

        row = (
            await db.execute(select(AppSetting).where(AppSetting.key == RUNTIME_SETTINGS_KEY))
        ).scalar_one_or_none()
        if not row:
            row = AppSetting(key=RUNTIME_SETTINGS_KEY, value=current)
            db.add(row)
        else:
            row.value = current
        await db.commit()
        self._cache = current
        return dict(current)

    def to_public_view(self, cfg: dict[str, Any]) -> dict[str, Any]:
        return {
            "llm_base_url": cfg.get("llm_base_url", ""),
            "llm_api_key_masked": _mask_secret(str(cfg.get("llm_api_key", ""))),
            "llm_enabled": bool(str(cfg.get("llm_api_key", "")).strip()),
            "llm_model": cfg.get("llm_model", ""),
            "custom_focus_prompt": cfg.get("custom_focus_prompt", ""),
            "telegram_bot_token_masked": _mask_secret(str(cfg.get("telegram_bot_token", ""))),
            "telegram_chat_id": cfg.get("telegram_chat_id", ""),
            "feishu_webhook_url": cfg.get("feishu_webhook_url", ""),
            "smtp_host": cfg.get("smtp_host", ""),
            "smtp_port": int(cfg.get("smtp_port") or 465),
            "smtp_user": cfg.get("smtp_user", ""),
            "smtp_password_masked": _mask_secret(str(cfg.get("smtp_password", ""))),
            "smtp_to": cfg.get("smtp_to", ""),
        }


runtime_settings_service = RuntimeSettingsService()
