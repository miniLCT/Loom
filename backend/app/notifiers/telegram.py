from typing import Any

import httpx

from app.config import settings
from app.notifiers.base import BaseNotifier, PushMessage


class TelegramNotifier(BaseNotifier):
    notifier_type = "telegram"
    description = "Telegram Bot 实时快讯与每日织锦推送"

    def render_markdown(self, message: PushMessage) -> str:
        lines = [f"🧵 **{message.title}**", f"_{message.subtitle}_", ""]
        for idx, item in enumerate(message.items, start=1):
            lines.append(
                f"**{idx}. [{item.channel_name} · {item.signal_score}]** {item.title}"
            )
            lines.append(f"   {item.tldr}")
            lines.append(f"   🔗 [阅读原文]({item.url}) · {item.source_name}")
            lines.append("")
        return "\n".join(lines).strip()

    def build_payload(self, message: PushMessage, config: dict[str, Any]) -> dict[str, Any]:
        chat_id = config.get("chat_id") or settings.telegram_chat_id
        return {
            "chat_id": chat_id or "<YOUR_TELEGRAM_CHAT_ID>",
            "text": self.render_markdown(message),
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }

    async def send(self, message: PushMessage, config: dict[str, Any]) -> tuple[bool, str | None]:
        bot_token = (config.get("bot_token") or settings.telegram_bot_token or "").strip()
        chat_id = str(config.get("chat_id") or settings.telegram_chat_id or "").strip()
        if not bot_token or not chat_id:
            return False, "未配置 Telegram bot_token 或 chat_id（已生成预览，填入凭据后即可真实发送）"

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = self.build_payload(message, {"chat_id": chat_id})
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
            return True, None
        except Exception as exc:
            return False, str(exc)
