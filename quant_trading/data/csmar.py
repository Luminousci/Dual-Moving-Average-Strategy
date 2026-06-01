from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from quant_trading.data.base import BaseDataSource, normalize_bars


DEFAULT_CSMAR_FIELD_MAP = {
    "Stkcd": "symbol",
    "Trddt": "trade_date",
    "Opnprc": "open",
    "Hiprc": "high",
    "Loprc": "low",
    "Clsprc": "close",
    "Dnshrtrd": "volume",
}


@dataclass
class CSMARCsvDataSource(BaseDataSource):
    csv_path: str
    field_map: dict[str, str] = field(default_factory=lambda: DEFAULT_CSMAR_FIELD_MAP.copy())
    encoding: str | None = None

    def get_daily_bars(
        self,
        symbol: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        df = pd.read_csv(self.csv_path, encoding=self.encoding)
        bars = normalize_bars(df, self.field_map)
        return _filter_bars(bars, symbol, start_date, end_date)


@dataclass
class CSMARSqlDataSource(BaseDataSource):
    url: str
    table: str
    field_map: dict[str, str] = field(default_factory=lambda: DEFAULT_CSMAR_FIELD_MAP.copy())
    symbol_column: str = "Stkcd"
    date_column: str = "Trddt"

    def get_daily_bars(
        self,
        symbol: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> pd.DataFrame:
        try:
            from sqlalchemy import create_engine, text
        except ImportError as exc:
            raise ImportError("SQL database access requires SQLAlchemy. Install requirements.txt first.") from exc

        engine = create_engine(self.url)
        clauses = [f"{self.symbol_column} = :symbol"]
        params: dict[str, str] = {"symbol": str(symbol).zfill(6)}

        if start_date:
            clauses.append(f"{self.date_column} >= :start_date")
            params["start_date"] = start_date
        if end_date:
            clauses.append(f"{self.date_column} <= :end_date")
            params["end_date"] = end_date

        query = text(
            f"""
            SELECT *
            FROM {self.table}
            WHERE {" AND ".join(clauses)}
            ORDER BY {self.date_column}
            """
        )
        with engine.connect() as conn:
            df = pd.read_sql_query(query, conn, params=params)

        bars = normalize_bars(df, self.field_map)
        return _filter_bars(bars, symbol, start_date, end_date)


def _filter_bars(
    bars: pd.DataFrame,
    symbol: str,
    start_date: str | None,
    end_date: str | None,
) -> pd.DataFrame:
    target_symbol = str(symbol).zfill(6)
    out = bars[bars["symbol"] == target_symbol].copy()

    if start_date:
        out = out[out["trade_date"] >= pd.Timestamp(start_date)]
    if end_date:
        out = out[out["trade_date"] <= pd.Timestamp(end_date)]

    return out.reset_index(drop=True)
