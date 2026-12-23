from app.adapters.arxiv import ArxivAdapter
from app.adapters.base import BaseAdapter
from app.adapters.blockbeats import BlockBeatsAdapter
from app.adapters.defillama import DeFiLlamaAdapter
from app.adapters.github_trending import GitHubTrendingAdapter
from app.adapters.hackernews import HackerNewsAdapter
from app.adapters.huggingface import HuggingFacePapersAdapter
from app.adapters.rss import RSSAdapter
from app.adapters.wallstreetcn import WallstreetCNAdapter


class AdapterRegistry:
    """Central registry for pluggable data source adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, BaseAdapter] = {}

    def register(self, adapter: BaseAdapter) -> None:
        self._adapters[adapter.adapter_type] = adapter

    def get(self, adapter_type: str) -> BaseAdapter:
        adapter = self._adapters.get(adapter_type)
        if not adapter:
            available = ", ".join(sorted(self._adapters.keys()))
            raise KeyError(f"Unknown adapter_type '{adapter_type}'. Available: {available}")
        return adapter

    def list_types(self) -> list[str]:
        return sorted(self._adapters.keys())

    def describe_all(self) -> list[dict[str, str]]:
        return [
            {"adapter_type": a.adapter_type, "description": a.description}
            for a in self._adapters.values()
        ]


adapter_registry = AdapterRegistry()
adapter_registry.register(RSSAdapter())
adapter_registry.register(HackerNewsAdapter())
adapter_registry.register(ArxivAdapter())
adapter_registry.register(HuggingFacePapersAdapter())
adapter_registry.register(DeFiLlamaAdapter())
adapter_registry.register(GitHubTrendingAdapter())
adapter_registry.register(WallstreetCNAdapter())
adapter_registry.register(BlockBeatsAdapter())
