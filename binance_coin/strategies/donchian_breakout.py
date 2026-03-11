import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies.base import StrategyContext, StrategyResult
from binance_coin.utils.common import calculate_profit_percentage


def evaluate(df: pd.DataFrame, current_price: float, context: StrategyContext) -> StrategyResult:
    if df is None or len(df) < 2:
        return StrategyResult(PositionState.NONE, current_price, "insufficient_data")

    last_candle = df.iloc[-1]
    previous_candle = df.iloc[-2]

    breakout_buy = current_price > last_candle["DONCHIAN_HIGH_20"] and last_candle["volume"] > last_candle["VOLUME_SMA20"]
    if breakout_buy and context.current_position != PositionState.CO_VI_THE.value:
        return StrategyResult(PositionState.CO_VI_THE, current_price, "donchian_breakout_buy")

    if context.current_position == PositionState.CO_VI_THE.value and context.buy_price:
        profit_percent = calculate_profit_percentage(context.buy_price, current_price)
        atr_stop_price = context.buy_price - 1.5 * last_candle["ATR14"]
        trailing_floor = max(context.max_profit * 0.65, 2.0)

        if current_price <= atr_stop_price or profit_percent <= -2.5:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "donchian_atr_stop")
        if context.max_profit >= 4.0 and profit_percent < trailing_floor:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "donchian_trailing_exit")
        if current_price < last_candle["DONCHIAN_LOW_10"]:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "donchian_channel_exit")
        if previous_candle["RSI14"] >= 70 and last_candle["RSI14"] < 65:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "donchian_momentum_fade")

    return StrategyResult(PositionState.NONE, current_price, "hold")