import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html
import smtplib
from typing import Any

from app.notifiers.base import BaseNotifier, PushMessage


class EmailNotifier(BaseNotifier):
    notifier_type = "email"
    description = "HTML 精排邮件日报（SMTP 支持 Gmail / QQ / 163 / 企业邮箱）"

    def render_markdown(self, message: PushMessage) -> str:
        lines = [f"# {message.title}", f"_{message.subtitle}_", ""]
        for idx, item in enumerate(message.items, start=1):
            lines.append(f"### {idx}. [{item.channel_name} · 信号 {item.signal_score}] {item.title}")
            lines.append(item.tldr)
            if item.cross_domain_insight:
                lines.append(f"> 跨界推演：{item.cross_domain_insight}")
            lines.append(f"来源：{item.source_name} · {item.url}")
            lines.append("")
        return "\n".join(lines).strip()

    def _render_html(self, message: PushMessage) -> str:
        cards_html = []
        for idx, item in enumerate(message.items, start=1):
            insight_block = (
                f'<div style="margin-top:8px;padding:8px 12px;background:#eef2ff;border-left:3px solid #6366f1;'
                f'border-radius:6px;font-size:12.5px;color:#3730a3;">'
                f'<strong>跨界推演：</strong>{html.escape(item.cross_domain_insight)}</div>'
                if item.cross_domain_insight
                else ""
            )
            cards_html.append(
                f'<div style="margin-bottom:16px;padding:16px;border:1px solid #e4e4e7;border-radius:12px;background:#ffffff;">'
                f'<div style="font-size:11.5px;color:#6366f1;font-weight:600;margin-bottom:6px;">'
                f'#{idx} · {html.escape(item.channel_name)} · 信号分 {item.signal_score} · {html.escape(item.source_name)}</div>'
                f'<a href="{html.escape(item.url)}" style="font-size:15.5px;font-weight:600;color:#18181b;text-decoration:none;line-height:1.4;">'
                f'{html.escape(item.title)}</a>'
                f'<p style="margin:8px 0 0;font-size:13.5px;line-height:1.6;color:#52525b;">{html.escape(item.tldr)}</p>'
                f'{insight_block}</div>'
            )

        return (
            '<!doctype html><html><body style="margin:0;padding:24px;background:#faf9f5;'
            'font-family:-apple-system,BlinkMacSystemFont,PingFang SC,Inter,sans-serif;">'
            '<div style="max-width:640px;margin:0 auto;">'
            '<div style="margin-bottom:20px;padding:20px;border-radius:14px;background:#11131a;color:#f1f3f8;">'
            '<div style="font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:#818cf8;">LOOM · 织讯日报</div>'
            f'<h1 style="margin:6px 0 4px;font-size:20px;line-height:1.3;">{html.escape(message.title)}</h1>'
            f'<div style="font-size:13px;color:#a1a8bc;">{html.escape(message.subtitle)}</div>'
            "</div>"
            + "".join(cards_html)
            + '<div style="text-align:center;font-size:11.5px;color:#71717a;margin-top:20px;">'
            "由 Loom（织讯）个人情报平台自动编织发送</div></div></body></html>"
        )

    def build_payload(self, message: PushMessage, config: dict[str, Any]) -> dict[str, Any]:
        return {
            "to": config.get("to_email") or "<YOUR_EMAIL>",
            "subject": f"Loom · {message.title}",
            "items_count": len(message.items),
            "html_length": len(self._render_html(message)),
        }

    async def send(self, message: PushMessage, config: dict[str, Any]) -> tuple[bool, str | None]:
        smtp_host = (config.get("smtp_host") or "").strip()
        smtp_port = int(config.get("smtp_port") or 465)
        smtp_user = (config.get("smtp_user") or "").strip()
        smtp_password = (config.get("smtp_password") or "").strip()
        to_email = (config.get("to_email") or smtp_user).strip()

        if not smtp_host or not smtp_user or not smtp_password or not to_email:
            return False, "未完整配置 SMTP 参数（请在「系统设置」或规则中填写 SMTP 服务器、账号与授权码）"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Loom · {message.title}"
        msg["From"] = smtp_user
        msg["To"] = to_email
        msg.attach(MIMEText(self.render_markdown(message), "plain", "utf-8"))
        msg.attach(MIMEText(self._render_html(message), "html", "utf-8"))

        def _send_sync() -> None:
            if smtp_port == 465:
                with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15) as server:
                    server.login(smtp_user, smtp_password)
                    server.sendmail(smtp_user, [to_email], msg.as_string())
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_password)
                    server.sendmail(smtp_user, [to_email], msg.as_string())

        try:
            await asyncio.to_thread(_send_sync)
            return True, None
        except Exception as exc:
            return False, str(exc)
