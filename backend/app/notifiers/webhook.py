from typing import Any

import httpx

from app.notifiers.base import BaseNotifier, PushMessage


class WebhookNotifier(BaseNotifier):
    notifier_type = "webhook"
    description = "通用 JSON Webhook（可对接 Discord / 企业微信 / n8n / 自建服务）"

    def render_markdown(self, message: PushMessage) -> str:
        lines = [f"### {message.title}", message.subtitle, ""]
        for item in message.items:
            lines.append(f"- **[{item.channel_name} · {item.signal_score}]** [{item.title}]({item.url})")
        return "\n".join(lines)

    def build_payload(self, message: PushMessage, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "source": "loom",
            "title": message.title,
            "subtitle": message.subtitle,
            "items": [
                {
                    "title": it.title,
                    "tldr": it.tldr,
                    "url": it.url,
                    "channel": it.channel_name,
                    "source": it.source_name,
                    "signal_score": it.signal_score,
                    "cross_domain_insight": it.cross_domain_insight,
                }
                for it in message.items
            ],
        }

    async def send(self, message: PushMessage, config: dict[str, Any]) -> tuple[bool, str | None]:
        url = (config.get("url") or "").strip()
        if not url:
            return False, "未配置 Webhook 目标 url"

        payload = self.build_payload(message, config)
        headers = {"Content-Type": "application/json", **(config.get("headers") or {})}
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
            return True, None
        except Exception as exc:
            return False, str(exc)
