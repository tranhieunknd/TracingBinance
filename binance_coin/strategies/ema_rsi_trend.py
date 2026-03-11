import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies.base import StrategyContext, StrategyResult
from binance_coin.utils.common import calculate_profit_percentage


def evaluate(df: pd.DataFrame, current_price: float, context: StrategyContext) -> StrategyResult:
    if df is None or len(df) < 2:
        return StrategyResult(PositionState.NONE, current_price, "insufficient_data")

    last_candle = df.iloc[-1]
    previous_candle = df.iloc[-2]

    bullish_trend = last_candle["EMA21"] > last_candle["EMA55"] and current_price > last_candle["EMA21"]
    rsi_breakout = previous_candle["RSI14"] <= 55 and last_candle["RSI14"] > 55
    if bullish_trend and rsi_breakout and context.current_position != PositionState.CO_VI_THE.value:
        return StrategyResult(PositionState.CO_VI_THE, current_price, "ema_rsi_trend_buy")

    if context.current_position == PositionState.CO_VI_THE.value and context.buy_price:
        profit_percent = calculate_profit_percentage(context.buy_price, current_price)
        trailing_floor = max(context.max_profit * 0.6, 1.5)
        if profit_percent <= -2.0:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "ema_rsi_stop_loss")
        if context.max_profit >= 3.0 and profit_percent < trailing_floor:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "ema_rsi_trailing_exit")
        if last_candle["RSI14"] < 45 or current_price < last_candle["EMA21"]:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "ema_rsi_trend_lost")

    return StrategyResult(PositionState.NONE, current_price, "hold")