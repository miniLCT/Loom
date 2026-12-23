from app.notifiers.base import BaseNotifier
from app.notifiers.email import EmailNotifier
from app.notifiers.feishu import FeishuNotifier
from app.notifiers.telegram import TelegramNotifier
from app.notifiers.webhook import WebhookNotifier


class NotifierRegistry:
    def __init__(self) -> None:
        self._notifiers: dict[str, BaseNotifier] = {}

    def register(self, notifier: BaseNotifier) -> None:
        self._notifiers[notifier.notifier_type] = notifier

    def get(self, notifier_type: str) -> BaseNotifier:
        notifier = self._notifiers.get(notifier_type)
        if not notifier:
            raise KeyError(f"Unknown notifier_type '{notifier_type}'")
        return notifier

    def list_types(self) -> list[str]:
        return sorted(self._notifiers.keys())


notifier_registry = NotifierRegistry()
notifier_registry.register(TelegramNotifier())
notifier_registry.register(FeishuNotifier())
notifier_registry.register(EmailNotifier())
notifier_registry.register(WebhookNotifier())
