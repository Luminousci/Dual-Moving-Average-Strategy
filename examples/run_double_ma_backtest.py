from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from quant_trading.backtest import BacktestEngine
from quant_trading.config import BacktestConfig
from quant_trading.data import CSMARCsvDataSource, CSMARSqlDataSource
from quant_trading.strategies import DoubleMovingAverageStrategy


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a double moving average backtest with CSMAR data.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", help="Path to a CSMAR daily market CSV file.")
    source.add_argument("--sql-url", help="SQLAlchemy URL for CSMAR database.")
    parser.add_argument("--table", default="TRD_Dalyr", help="CSMAR table name when using --sql-url.")
    parser.add_argument("--symbol", required=True, help="Stock code, for example 000001.")
    parser.add_argument("--start", default=None, help="Start date, for example 2018-01-01.")
    parser.add_argument("--end", default=None, help="End date, for example 2023-12-31.")
    parser.add_argument("--short-window", type=int, default=5)
    parser.add_argument("--long-window", type=int, default=20)
    parser.add_argument("--initial-cash", type=float, default=1_000_000.0)
    parser.add_argument("--commission-rate", type=float, default=0.0003)
    parser.add_argument("--slippage-rate", type=float, default=0.0002)
    parser.add_argument("--output-dir", default="output")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.csv:
        data_source = CSMARCsvDataSource(args.csv)
    else:
        data_source = CSMARSqlDataSource(args.sql_url, args.table)

    bars = data_source.get_daily_bars(args.symbol, args.start, args.end)
    if bars.empty:
        raise SystemExit("No market data found. Please check symbol/date range/CSMAR field mapping.")

    strategy = DoubleMovingAverageStrategy(args.short_window, args.long_window)
    signals = strategy.generate_signals(bars)

    config = BacktestConfig(
        initial_cash=args.initial_cash,
        commission_rate=args.commission_rate,
        slippage_rate=args.slippage_rate,
    )
    result = BacktestEngine(config).run(signals)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    result.equity_curve.to_csv(output_dir / "equity_curve.csv", index=False, encoding="utf-8-sig")
    result.trades.to_csv(output_dir / "trades.csv", index=False, encoding="utf-8-sig")
    plot_equity_curve(result.equity_curve, output_dir / "equity_curve.png")

    print("Backtest metrics")
    for key, value in result.metrics.items():
        print(f"{key}: {value:.6f}")
    print(f"Outputs saved to: {output_dir.resolve()}")


def plot_equity_curve(equity_curve, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(equity_curve["trade_date"], equity_curve["total_value"], label="Equity")
    ax.set_title("Double Moving Average Backtest")
    ax.set_xlabel("Date")
    ax.set_ylabel("Portfolio Value")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
