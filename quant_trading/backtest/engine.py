from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quant_trading.config import BacktestConfig


@dataclass
class BacktestResult:
    equity_curve: pd.DataFrame
    trades: pd.DataFrame
    metrics: dict[str, float]


class BacktestEngine:
    def __init__(self, config: BacktestConfig | None = None) -> None:
        self.config = config or BacktestConfig()

    def run(self, signals: pd.DataFrame) -> BacktestResult:
        required = {"trade_date", "close", "target_position"}
        missing = required.difference(signals.columns)
        if missing:
            raise ValueError(f"signals missing required columns: {sorted(missing)}")
        if signals.empty:
            raise ValueError("signals is empty.")

        cfg = self.config
        cash = cfg.initial_cash
        shares = 0
        rows: list[dict[str, float]] = []
        trades: list[dict[str, float]] = []

        for row in signals.sort_values("trade_date").itertuples(index=False):
            price = float(row.close)
            target_position = int(row.target_position)
            trade_date = pd.Timestamp(row.trade_date)

            portfolio_value_before_trade = cash + shares * price
            target_shares = self._target_shares(portfolio_value_before_trade, price, target_position)
            delta_shares = target_shares - shares

            if delta_shares != 0:
                fill_price = self._fill_price(price, delta_shares)
                turnover = abs(delta_shares) * fill_price
                commission = turnover * cfg.commission_rate

                if delta_shares > 0:
                    max_affordable = int(cash / (fill_price * (1 + cfg.commission_rate)) // cfg.lot_size * cfg.lot_size)
                    delta_shares = min(delta_shares, max_affordable)
                    turnover = abs(delta_shares) * fill_price
                    commission = turnover * cfg.commission_rate

                if delta_shares != 0:
                    cash -= delta_shares * fill_price + commission
                    shares += delta_shares
                    trades.append(
                        {
                            "trade_date": trade_date,
                            "side": "BUY" if delta_shares > 0 else "SELL",
                            "price": fill_price,
                            "shares": abs(delta_shares),
                            "turnover": turnover,
                            "commission": commission,
                        }
                    )

            market_value = shares * price
            total_value = cash + market_value
            rows.append(
                {
                    "trade_date": trade_date,
                    "cash": cash,
                    "shares": shares,
                    "close": price,
                    "market_value": market_value,
                    "total_value": total_value,
                }
            )

        equity_curve = pd.DataFrame(rows)
        trades_df = pd.DataFrame(trades)
        metrics = calculate_metrics(equity_curve, cfg.initial_cash)
        return BacktestResult(equity_curve=equity_curve, trades=trades_df, metrics=metrics)

    def _target_shares(self, portfolio_value: float, price: float, target_position: int) -> int:
        if target_position <= 0:
            return 0
        raw_shares = portfolio_value / price
        return int(raw_shares // self.config.lot_size * self.config.lot_size)

    def _fill_price(self, close_price: float, delta_shares: int) -> float:
        direction = 1 if delta_shares > 0 else -1
        return close_price * (1 + direction * self.config.slippage_rate)


def calculate_metrics(equity_curve: pd.DataFrame, initial_cash: float) -> dict[str, float]:
    curve = equity_curve.copy()
    curve["daily_return"] = curve["total_value"].pct_change().fillna(0.0)

    final_value = float(curve["total_value"].iloc[-1])
    total_return = final_value / initial_cash - 1
    days = max(len(curve), 1)
    annual_return = (1 + total_return) ** (252 / days) - 1

    annual_volatility = float(curve["daily_return"].std(ddof=0) * np.sqrt(252))
    sharpe = annual_return / annual_volatility if annual_volatility > 0 else np.nan

    running_max = curve["total_value"].cummax()
    drawdown = curve["total_value"] / running_max - 1
    max_drawdown = float(drawdown.min())

    return {
        "final_value": final_value,
        "total_return": float(total_return),
        "annual_return": float(annual_return),
        "annual_volatility": annual_volatility,
        "sharpe": float(sharpe),
        "max_drawdown": max_drawdown,
    }
