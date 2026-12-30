"""本地缓存数据提供者

用于离线 demo 与国际场景兜底。
"""
from __future__ import annotations

from typing import Any

from .adapter import MarketDataAdapter


CACHED_MACRO = {
    "japan": [
        {"year": 1985, "gdp_growth": 5.0, "inflation": 2.0, "unemployment": 2.6, "usd_jpy": 250},
        {"year": 1986, "gdp_growth": 2.9, "inflation": 0.6, "unemployment": 2.8, "usd_jpy": 165},
        {"year": 1987, "gdp_growth": 4.2, "inflation": 0.1, "unemployment": 2.8, "usd_jpy": 125},
        {"year": 1988, "gdp_growth": 6.3, "inflation": 0.7, "unemployment": 2.5, "usd_jpy": 128},
        {"year": 1989, "gdp_growth": 5.4, "inflation": 2.3, "unemployment": 2.3, "usd_jpy": 138},
        {"year": 1990, "gdp_growth": 5.6, "inflation": 3.1, "unemployment": 2.1, "usd_jpy": 145},
        {"year": 1991, "gdp_growth": 3.4, "inflation": 3.3, "unemployment": 2.1, "usd_jpy": 125},
        {"year": 1992, "gdp_growth": 0.8, "inflation": 1.7, "unemployment": 2.2, "usd_jpy": 125},
        {"year": 1993, "gdp_growth": 0.6, "inflation": 1.3, "unemployment": 2.5, "usd_jpy": 111},
        {"year": 1994, "gdp_growth": 0.9, "inflation": 0.7, "unemployment": 2.9, "usd_jpy": 100},
    ],
    "germany": [
        {"year": 2019, "gdp_growth": 1.0, "inflation": 1.4, "unemployment": 3.2},
        {"year": 2020, "gdp_growth": -3.8, "inflation": 0.5, "unemployment": 3.8},
        {"year": 2021, "gdp_growth": 3.2, "inflation": 3.1, "unemployment": 3.6},
        {"year": 2022, "gdp_growth": 1.8, "inflation": 6.9, "unemployment": 3.3},
        {"year": 2023, "gdp_growth": -0.3, "inflation": 5.9, "unemployment": 3.4},
    ],
}

CACHED_INDICES = {
    "nikkei_225": [
        {"date": "1985-01-04", "close": 11543},
        {"date": "1989-12-29", "close": 38915},
        {"date": "1990-10-01", "close": 21810},
        {"date": "1992-01-01", "close": 22984},
    ],
}


class CachedProvider(MarketDataAdapter):
    """本地缓存数据提供者。"""

    def name(self) -> str:
        return "cached"

    def get_macro_history(self, country: str, start_year: int, end_year: int) -> list[dict[str, Any]]:
        records = CACHED_MACRO.get(country.lower(), [])
        return [r for r in records if start_year <= r["year"] <= end_year]

    def get_index_history(self, symbol: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        return CACHED_INDICES.get(symbol.lower(), [])

    def get_fx_history(self, pair: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        return []

    def health(self) -> dict[str, Any]:
        return {"available": True, "name": self.name()}


def get_cached_provider() -> CachedProvider:
    return CachedProvider()
