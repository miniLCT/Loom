from typing import Any

import httpx

from app.config import settings
from app.notifiers.base import BaseNotifier, PushMessage


class FeishuNotifier(BaseNotifier):
    notifier_type = "feishu"
    description = "飞书（Lark）自定义机器人交互式卡片推送"

    def render_markdown(self, message: PushMessage) -> str:
        lines = [f"**{message.title}**", message.subtitle, "---"]
        for idx, item in enumerate(message.items, start=1):
            lines.append(
                f"**{idx}. [{item.channel_name} | 信号 {item.signal_score}]** [{item.title}]({item.url})"
            )
            lines.append(f"> {item.tldr}")
            if item.cross_domain_insight:
                lines.append(f"💡 跨界推演：{item.cross_domain_insight}")
            lines.append("")
        return "\n".join(lines).strip()

    def build_payload(self, message: PushMessage, config: dict[str, Any]) -> dict[str, Any]:
        elements: list[dict[str, Any]] = [
            {"tag": "markdown", "content": f"*{message.subtitle}*"},
            {"tag": "hr"},
        ]
        for idx, item in enumerate(message.items, start=1):
            block = (
                f"**{idx}. [{item.channel_name} · {item.signal_score}]** "
                f"[{item.title}]({item.url})\n"
                f"{item.tldr}"
            )
            elements.append({"tag": "markdown", "content": block})

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "template": "indigo",
                    "title": {"tag": "plain_text", "content": f"Loom · {message.title}"},
                },
                "elements": elements,
            },
        }

    async def send(self, message: PushMessage, config: dict[str, Any]) -> tuple[bool, str | None]:
        webhook_url = (config.get("webhook_url") or settings.feishu_webhook_url or "").strip()
        if not webhook_url:
            return False, "未配置飞书 webhook_url（已生成卡片预览，填入 Webhook 后即可真实推送）"

        payload = self.build_payload(message, config)
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(webhook_url, json=payload)
                resp.raise_for_status()
            return True, None
        except Exception as exc:
            return False, str(exc)
