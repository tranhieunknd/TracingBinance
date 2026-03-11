import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies import current_ma, donchian_breakout, filtered_ma
from binance_coin.strategies.base import StrategyContext, StrategyResult


def evaluate(df: pd.DataFrame, current_price: float, context: StrategyContext) -> StrategyResult:
    if df is None or len(df) < 2:
        return StrategyResult(PositionState.NONE, current_price, "insufficient_data")

    last_candle = df.iloc[-1]
    volatility_ratio = last_candle["ATR14"] / current_price if current_price else 0.0
    trending = current_price > last_candle["EMA55"] and last_candle["EMA21"] > last_candle["EMA55"]

    if trending and volatility_ratio >= 0.018:
        result = donchian_breakout.evaluate(df, current_price, context)
        if result.position != PositionState.NONE:
            return result

    if trending:
        result = filtered_ma.evaluate(df, current_price, context)
        if result.position != PositionState.NONE:
            return result

    return current_ma.evaluate(df, current_price, context)