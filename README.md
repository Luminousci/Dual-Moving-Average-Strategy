# CSMAR 双均线量化回测框架

这是一套轻量级 Python 量化交易代码，包含：

- CSMAR 数据接口：支持本地 CSV 文件，也支持 SQLAlchemy 数据库连接。
- 回测框架：按日收盘价调仓，支持手续费、滑点、现金、持仓和净值曲线。
- 策略模块：双均线策略，短均线上穿长均线买入，下穿卖出。
- 示例脚本：`examples/run_double_ma_backtest.py`

## 安装依赖

```bash
pip install -r requirements.txt
```

## CSMAR CSV 数据格式

推荐先用 CSMAR 导出日行情 CSV，至少包含以下字段之一：

| 标准字段 | 常见 CSMAR 字段 |
| --- | --- |
| symbol | Stkcd |
| trade_date | Trddt |
| open | Opnprc |
| high | Hiprc |
| low | Loprc |
| close | Clsprc |
| volume | Dnshrtrd |

示例：

```bash
python examples/run_double_ma_backtest.py --csv data/TRD_Dalyr.csv --symbol 000001 --start 2018-01-01 --end 2023-12-31
```

## 使用数据库连接

如果你的 CSMAR 数据已落在 SQL Server、MySQL 或 PostgreSQL 中，可以传入 SQLAlchemy URL：

```python
from quant_trading.data.csmar import CSMARSqlDataSource

ds = CSMARSqlDataSource(
    url="mssql+pyodbc://user:password@dsn_name",
    table="TRD_Dalyr",
)
bars = ds.get_daily_bars("000001", "2018-01-01", "2023-12-31")
```

不同机构的 CSMAR 表名、字段名可能略有差异，可以在初始化数据源时传入 `field_map` 覆盖默认映射。

## 输出结果

示例脚本会输出绩效指标，并生成：

- `output/equity_curve.csv`
- `output/trades.csv`
- `output/equity_curve.png`
