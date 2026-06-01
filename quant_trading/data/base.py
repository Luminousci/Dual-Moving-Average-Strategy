from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol

import pandas as pd


REQUIRED_BAR_COLUMNS = ["symbol", "trade_date", "open", "high", "low", "close", "volume"]


class DataSource(Protocol):
    def get_daily_bars(
        self,
        symbol: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        """Return daily OHLCV bars with standardized columns."""


class BaseDataSource(ABC):
    @abstractmethod
    def get_daily_bars(
        self,
        symbol: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        raise NotImplementedError


def normalize_bars(df: pd.DataFrame, field_map: dict[str, str] | None = None) -> pd.DataFrame:
    """Normalize CSMAR-like market data into the framework's OHLCV schema."""
    if df.empty:
        return pd.DataFrame(columns=REQUIRED_BAR_COLUMNS)

    rename_map = field_map or {}
    bars = df.rename(columns=rename_map).copy()

    missing = [col for col in REQUIRED_BAR_COLUMNS if col not in bars.columns]
    if missing:
        raise ValueError(f"Missing required columns after normalization: {missing}")

    bars = bars[REQUIRED_BAR_COLUMNS].copy()
    bars["symbol"] = bars["symbol"].astype(str).str.zfill(6)
    bars["trade_date"] = pd.to_datetime(bars["trade_date"])

    numeric_cols = ["open", "high", "low", "close", "volume"]
    for col in numeric_cols:
        bars[col] = pd.to_numeric(bars[col], errors="coerce")

    bars = bars.dropna(subset=["trade_date", "open", "high", "low", "close"])
    bars = bars.sort_values("trade_date").drop_duplicates(["symbol", "trade_date"])
    return bars.reset_index(drop=True)
