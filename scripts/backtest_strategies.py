import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import requests
from dotenv import load_dotenv

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies import StrategyContext, list_strategy_names
from binance_coin.strategies.registry import enrich_market_data, get_strategy


BINANCE_KLINES_URL = "https://api.binance.com/api/v3/klines"
ROUND_TRIP_FEE_PCT = 0.2
DEFAULT_SYMBOLS = [
    "BTCUSDT",
    "ETHUSDT",
    "SOLUSDT",
    "NEARUSDT",
    "RVNUSDT",
    "IOSTUSDT",
    "UMAUSDT",
    "AXLUSDT",
]


@dataclass
class BacktestMetrics:
    symbol: str
    strategy: str
    trades: int
    win_rate: float
    total_return_pct: float
    avg_trade_pct: float
    max_drawdown_pct: float
    ending_capital: float


def fetch_klines(symbol: str, interval: str, limit: int) -> pd.DataFrame:
    response = requests.get(
        BINANCE_KLINES_URL,
        params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=30,
    )
    response.raise_for_status()
    raw = response.json()
    if not raw or isinstance(raw, dict):
        raise ValueError(f"No kline data for {symbol}: {raw}")

    df = pd.DataFrame(
        raw,
        columns=[
            "open_time",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "close_time",
            "quote_asset_volume",
            "number_of_trades",
            "taker_buy_base_asset_volume",
            "taker_buy_quote_asset_volume",
            "ignore",
        ],
    )
    for column in ["open", "high", "low", "close", "volume"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df.dropna(inplace=True)
    return df[["open_time", "open", "high", "low", "close", "volume"]].copy()


def max_drawdown_pct(equity_curve: list[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    drawdown = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        if peak:
            drawdown = max(drawdown, (peak - equity) / peak * 100)
    return drawdown


def backtest_strategy(symbol: str, strategy_name: str, df: pd.DataFrame) -> BacktestMetrics:
    strategy = get_strategy(strategy_name)
    market = enrich_market_data(df)
    capital = 1000.0
    entry_price = 0.0
    current_position = PositionState.KHONG_VI_THE.value
    max_profit = 0.0
    trade_results: list[float] = []
    equity_curve = [capital]

    for idx in range(1, len(market)):
        current_slice = market.iloc[: idx + 1]
        current_price = float(current_slice.iloc[-1]["close"])
        context = StrategyContext(
            symbol=symbol,
            interval="backtest",
            current_position=current_position,
            buy_price=entry_price,
            max_profit=max_profit,
            configured_take_profit=0.0,
        )
        decision = strategy(current_slice, current_price, context)

        if current_position == PositionState.CO_VI_THE.value and entry_price:
            max_profit = max(max_profit, ((current_price - entry_price) / entry_price) * 100)

        if decision.position == PositionState.CO_VI_THE and current_position != PositionState.CO_VI_THE.value:
            current_position = PositionState.CO_VI_THE.value
            entry_price = current_price
            max_profit = 0.0
        elif decision.position == PositionState.KHONG_VI_THE and current_position == PositionState.CO_VI_THE.value:
            trade_return_pct = ((current_price / entry_price) - 1.0) * 100.0 - ROUND_TRIP_FEE_PCT
            trade_results.append(trade_return_pct)
            capital *= 1 + trade_return_pct / 100.0
            equity_curve.append(capital)
            current_position = PositionState.KHONG_VI_THE.value
            entry_price = 0.0
            max_profit = 0.0

    if current_position == PositionState.CO_VI_THE.value and entry_price:
        final_price = float(market.iloc[-1]["close"])
        trade_return_pct = ((final_price / entry_price) - 1.0) * 100.0 - ROUND_TRIP_FEE_PCT
        trade_results.append(trade_return_pct)
        capital *= 1 + trade_return_pct / 100.0
        equity_curve.append(capital)

    wins = [value for value in trade_results if value > 0]
    return BacktestMetrics(
        symbol=symbol,
        strategy=strategy_name,
        trades=len(trade_results),
        win_rate=(len(wins) / len(trade_results) * 100.0) if trade_results else 0.0,
        total_return_pct=((capital / 1000.0) - 1.0) * 100.0,
        avg_trade_pct=(sum(trade_results) / len(trade_results)) if trade_results else 0.0,
        max_drawdown_pct=max_drawdown_pct(equity_curve),
        ending_capital=capital,
    )


def aggregate_metrics(metrics: list[BacktestMetrics]) -> dict[str, dict[str, float]]:
    summary: dict[str, dict[str, float]] = {}
    for strategy_name in list_strategy_names():
        items = [metric for metric in metrics if metric.strategy == strategy_name]
        if not items:
            continue
        total_start = 1000.0 * len(items)
        total_end = sum(item.ending_capital for item in items)
        trades = sum(item.trades for item in items)
        summary[strategy_name] = {
            "symbols": len(items),
            "trades": trades,
            "win_rate": sum(item.win_rate for item in items) / len(items),
            "avg_trade_pct": sum(item.avg_trade_pct for item in items) / len(items),
            "portfolio_return_pct": ((total_end / total_start) - 1.0) * 100.0,
            "worst_drawdown_pct": max(item.max_drawdown_pct for item in items),
        }
    return summary


def write_report(output_path: Path, metrics: list[BacktestMetrics], summary: dict[str, dict[str, float]], interval: str, limit: int):
    lines = [
        "# Strategy Backtest Report",
        "",
        f"- Interval: `{interval}`",
        f"- Candles per symbol: `{limit}`",
        f"- Round-trip fee assumption: `{ROUND_TRIP_FEE_PCT}%`",
        "",
        "## Portfolio Summary",
        "",
        "| Strategy | Symbols | Trades | Avg Win Rate | Avg Trade % | Portfolio Return % | Worst Drawdown % |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for strategy_name, values in sorted(summary.items(), key=lambda item: item[1]["portfolio_return_pct"], reverse=True):
        lines.append(
            f"| {strategy_name} | {values['symbols']} | {values['trades']} | {values['win_rate']:.2f} | {values['avg_trade_pct']:.2f} | {values['portfolio_return_pct']:.2f} | {values['worst_drawdown_pct']:.2f} |"
        )

    lines.extend([
        "",
        "## Per Symbol",
        "",
        "| Symbol | Strategy | Trades | Win Rate % | Total Return % | Avg Trade % | Max Drawdown % | Ending Capital |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ])
    for item in sorted(metrics, key=lambda metric: (metric.symbol, metric.strategy)):
        lines.append(
            f"| {item.symbol} | {item.strategy} | {item.trades} | {item.win_rate:.2f} | {item.total_return_pct:.2f} | {item.avg_trade_pct:.2f} | {item.max_drawdown_pct:.2f} | {item.ending_capital:.2f} |"
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Backtest configured strategies on Binance klines")
    parser.add_argument("--symbols", nargs="*", default=DEFAULT_SYMBOLS)
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--output", default="docs/strategy_report.md")
    parser.add_argument("--json-output", default="docs/strategy_report.json")
    args = parser.parse_args()

    metrics: list[BacktestMetrics] = []
    for symbol in args.symbols:
        try:
            df = fetch_klines(symbol, args.interval, args.limit)
        except Exception as exc:
            print(f"Skip {symbol}: {exc}")
            continue
        for strategy_name in list_strategy_names():
            metrics.append(backtest_strategy(symbol, strategy_name, df))

    summary = aggregate_metrics(metrics)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_report(output_path, metrics, summary, args.interval, args.limit)
    json_path = Path(args.json_output)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(
            {
                "summary": summary,
                "metrics": [asdict(metric) for metric in metrics],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(output_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()