from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class DigestCardItem:
    title: str
    tldr: str
    url: str
    channel_name: str
    source_name: str
    signal_score: int
    cross_domain_insight: str = ""


@dataclass
class PushMessage:
    title: str
    subtitle: str
    items: list[DigestCardItem] = field(default_factory=list)


class BaseNotifier(ABC):
    """Pluggable push notification channel interface."""

    notifier_type: str = ""
    description: str = ""

    @abstractmethod
    def render_markdown(self, message: PushMessage) -> str:
        """Render human-readable Markdown preview."""

    @abstractmethod
    def build_payload(self, message: PushMessage, config: dict[str, Any]) -> dict[str, Any]:
        """Build provider-specific API payload."""

    @abstractmethod
    async def send(self, message: PushMessage, config: dict[str, Any]) -> tuple[bool, str | None]:
        """Deliver notification; returns (ok, error_message)."""
