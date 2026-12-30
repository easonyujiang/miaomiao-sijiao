"""市场数据适配层

为沙盒引擎提供历史/当前宏观经济与行情数据。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MarketDataAdapter(ABC):
    """市场数据适配器接口。"""

    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def get_macro_history(self, country: str, start_year: int, end_year: int) -> list[dict[str, Any]]:
        """获取年度宏观经济指标。"""
        ...

    @abstractmethod
    def get_index_history(self, symbol: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        """获取指数历史行情。"""
        ...

    @abstractmethod
    def get_fx_history(self, pair: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        """获取汇率历史数据。"""
        ...

    @abstractmethod
    def health(self) -> dict[str, Any]:
        """健康检查。"""
        ...
