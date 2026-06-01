from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class DoubleMovingAverageStrategy:
    short_window: int = 5
    long_window: int = 20

    def __post_init__(self) -> None:
        if self.short_window <= 0 or self.long_window <= 0:
            raise ValueError("Moving average windows must be positive.")
        if self.short_window >= self.long_window:
            raise ValueError("short_window must be smaller than long_window.")

    def generate_signals(self, bars: pd.DataFrame) -> pd.DataFrame:
        if "close" not in bars.columns:
            raise ValueError("bars must contain a close column.")

        signals = bars.copy()
        signals["ma_short"] = signals["close"].rolling(self.short_window).mean()
        signals["ma_long"] = signals["close"].rolling(self.long_window).mean()
        signals["target_position"] = 0
        signals.loc[signals["ma_short"] > signals["ma_long"], "target_position"] = 1

        prev_target = signals["target_position"].shift(1).fillna(0)
        signals["signal"] = signals["target_position"] - prev_target
        return signals
