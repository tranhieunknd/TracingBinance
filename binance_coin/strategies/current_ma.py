import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.strategies.base import StrategyContext, StrategyResult
from binance_coin.utils.common import calculate_profit_percentage


def evaluate(df: pd.DataFrame, current_price: float, context: StrategyContext) -> StrategyResult:
    if df is None or len(df) < 2:
        return StrategyResult(PositionState.NONE, current_price, "insufficient_data")

    last_candle = df.iloc[-1]
    previous_candle = df.iloc[-2]

    ma_crossover_buy = (
        previous_candle["MA7"] < previous_candle["MA25"]
        and last_candle["MA7"] > last_candle["MA25"]
    )
    ma7_rising = last_candle["MA7"] > previous_candle["MA7"] and last_candle["MA7"] < current_price
    if ma_crossover_buy and ma7_rising and context.current_position != PositionState.CO_VI_THE.value:
        return StrategyResult(PositionState.CO_VI_THE, current_price, "ma_crossover_buy")

    if context.current_position == PositionState.CO_VI_THE.value and context.buy_price:
        profit_percent = calculate_profit_percentage(context.buy_price, current_price)
        if context.configured_take_profit and profit_percent > context.configured_take_profit:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "take_profit_cap")
        if profit_percent < -1.0:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "stop_loss_1pct")
        if context.max_profit * 2 / 3 > profit_percent > 2.0:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "cut_profit")
        if context.configured_take_profit == 0 and profit_percent >= 10.0:
            return StrategyResult(PositionState.KHONG_VI_THE, current_price, "fallback_take_profit")

    ma_crossover_sell = (
        previous_candle["MA7"] > previous_candle["MA25"]
        and last_candle["MA7"] < last_candle["MA25"]
    )
    ma7_falling = last_candle["MA7"] < previous_candle["MA7"]
    if ma_crossover_sell and ma7_falling and context.current_position == PositionState.CO_VI_THE.value:
        return StrategyResult(PositionState.KHONG_VI_THE, current_price, "ma_crossover_sell")

    return StrategyResult(PositionState.NONE, current_price, "hold")