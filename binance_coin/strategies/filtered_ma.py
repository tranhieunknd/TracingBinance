import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies.base import StrategyContext, StrategyResult
from binance_coin.utils.common import calculate_profit_percentage


def evaluate(df: pd.DataFrame, current_price: float, context: StrategyContext) -> StrategyResult:
    if df is None or len(df) < 2:
        return StrategyResult(PositionState.NONE, current_price, "insufficient_data")

    last_candle = df.iloc[-1]
    previous_candle = df.iloc[-2]

    crossover_up = previous_candle["MA7"] <= previous_candle["MA25"] and last_candle["MA7"] > last_candle["MA25"]
    trend_ok = last_candle["EMA21"] > last_candle["EMA55"] and current_price > last_candle["EMA21"]
    momentum_ok = 55 <= last_candle["RSI14"] <= 72
    volume_ok = last_candle["volume"] >= last_candle["VOLUME_SMA20"]
    if crossover_up and trend_ok and momentum_ok and volume_ok and context.current_position != PositionState.CO_VI_THE.value:
        return StrategyResult(PositionState.CO_VI_THE, current_price, "filtered_ma_buy")

    if context.current_position == PositionState.CO_VI_THE.value and context.buy_price:
        profit_percent = calculate_profit_percentage(context.buy_price, current_price)
        atr_stop_price = context.buy_price - 1.2 * last_candle["ATR14"]
        trailing_floor = max(context.max_profit * 0.55, 1.5)

        if current_price <= atr_stop_price or profit_percent <= -1.8:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "filtered_ma_stop_loss")
        if context.max_profit >= 3.0 and profit_percent < trailing_floor:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "filtered_ma_trailing_exit")
        if current_price < last_candle["EMA21"] or last_candle["RSI14"] < 48:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "filtered_ma_trend_lost")

    return StrategyResult(PositionState.NONE, current_price, "hold")