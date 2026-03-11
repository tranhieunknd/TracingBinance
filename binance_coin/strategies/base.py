from dataclasses import dataclass

from binance_coin.enums.position_state import PositionState


@dataclass(slots=True)
class StrategyContext:
    symbol: str
    interval: str
    current_position: int
    buy_price: float
    max_profit: float
    configured_take_profit: float = 0.0


@dataclass(slots=True)
class StrategyResult:
    position: PositionState
    price: float
    reason: str