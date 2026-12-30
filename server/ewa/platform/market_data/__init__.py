"""市场数据适配层
"""
from typing import Any

from .adapter import MarketDataAdapter
from .akshare_provider import AKShareProvider, get_akshare_provider
from .cached_provider import CachedProvider, get_cached_provider


class CompositeMarketDataAdapter(MarketDataAdapter):
    """复合适配器：优先尝试实时源，失败回退本地缓存。"""

    def __init__(self) -> None:
        self._providers = [get_akshare_provider(), get_cached_provider()]

    def name(self) -> str:
        return "composite"

    def get_macro_history(self, country: str, start_year: int, end_year: int) -> list[dict[str, Any]]:
        for provider in self._providers:
            try:
                data = provider.get_macro_history(country, start_year, end_year)
                if data:
                    return data
            except Exception:
                continue
        return []

    def get_index_history(self, symbol: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        for provider in self._providers:
            try:
                data = provider.get_index_history(symbol, start_date, end_date)
                if data:
                    return data
            except Exception:
                continue
        return []

    def get_fx_history(self, pair: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        for provider in self._providers:
            try:
                data = provider.get_fx_history(pair, start_date, end_date)
                if data:
                    return data
            except Exception:
                continue
        return []

    def health(self) -> dict[str, Any]:
        return {
            "name": self.name(),
            "providers": [p.health() for p in self._providers],
        }


# 全局默认实例
_default_adapter = CompositeMarketDataAdapter()


def get_market_data_adapter() -> MarketDataAdapter:
    return _default_adapter


__all__ = [
    "MarketDataAdapter",
    "AKShareProvider",
    "CachedProvider",
    "CompositeMarketDataAdapter",
    "get_akshare_provider",
    "get_cached_provider",
    "get_market_data_adapter",
]
