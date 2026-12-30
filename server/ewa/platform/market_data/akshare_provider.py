"""AKShare 数据提供者

主要覆盖中国宏观经济与 A 股指数。国际数据通过 cached_provider 兜底。
"""
from __future__ import annotations

from typing import Any

from .adapter import MarketDataAdapter


class AKShareProvider(MarketDataAdapter):
    """AKShare 数据提供者。"""

    def __init__(self) -> None:
        self._ak = None
        try:
            import akshare as ak

            self._ak = ak
        except Exception:
            pass

    def name(self) -> str:
        return "akshare"

    def _check(self) -> None:
        if self._ak is None:
            raise RuntimeError("akshare not available")

    def get_macro_history(self, country: str, start_year: int, end_year: int) -> list[dict[str, Any]]:
        self._check()
        if country.lower() != "china":
            raise NotImplementedError("AKShare 暂只支持中国宏观数据")

        results = []
        try:
            df = self._ak.macro_china_gdp()
            df = df[(df["季度"].str[:4].astype(int) >= start_year) & (df["季度"].str[:4].astype(int) <= end_year)]
            for _, row in df.iterrows():
                results.append({
                    "year": int(row["季度"][:4]),
                    "period": row["季度"],
                    "gdp_growth": float(row.get("GDP同比增长", 0)),
                })
        except Exception as exc:
            raise RuntimeError(f"Failed to fetch GDP: {exc}")
        return results

    def get_index_history(self, symbol: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        self._check()
        try:
            df = self._ak.index_zh_a_hist(symbol=symbol, period="daily", start_date=start_date, end_date=end_date)
            records = []
            for _, row in df.iterrows():
                records.append({
                    "date": row["日期"],
                    "open": float(row["开盘"]),
                    "close": float(row["收盘"]),
                    "high": float(row["最高"]),
                    "low": float(row["最低"]),
                })
            return records
        except Exception as exc:
            raise RuntimeError(f"Failed to fetch index: {exc}")

    def get_fx_history(self, pair: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        self._check()
        raise NotImplementedError("AKShare FX history not implemented")

    def health(self) -> dict[str, Any]:
        return {"available": self._ak is not None, "name": self.name()}


def get_akshare_provider() -> AKShareProvider:
    return AKShareProvider()
