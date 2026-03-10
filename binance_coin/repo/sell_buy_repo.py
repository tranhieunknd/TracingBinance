from datetime import datetime

import binance_coin.constants.labels as labels
import binance_coin.utils.common as common_utils
from tortoise.transactions import in_transaction

from binance_coin.enums.position_state import PositionState
from binance_coin.models.sell_buy import SellBuy


class SellBuyRepo:
    """Repository/service cho cac thao tac logic tren SellBuy ORM."""

    @staticmethod
    async def get_by_symbol_interval(coin_symbol: str, interval: str) -> SellBuy:
        return (
            await SellBuy.filter(coin_symbol=coin_symbol, interval=interval)
            .order_by("-modify_time")
            .first()
        )

    @staticmethod
    async def get_by_symbol_interval_stable(coin_symbol: str, interval: str) -> SellBuy:
        return (
            await SellBuy.filter(
                coin_symbol=coin_symbol,
                interval=interval,
                trade_status__in=[labels.TRADE_STATUS_OPEN],
            )
            .order_by("-modify_time")
            .first()
        )

    @staticmethod
    async def buy(coin_symbol: str, interval: str, amount: float):
        try:
            async with in_transaction():
                existing = (
                    await SellBuy.filter(
                        coin_symbol=coin_symbol,
                        interval=interval,
                        trade_status=labels.TRADE_STATUS_OPEN,
                    )
                    .order_by("-modify_time")
                    .first()
                )
                if existing:
                    return existing

                return await SellBuy.create(
                    coin_symbol=coin_symbol,
                    interval=interval,
                    buy_price=amount,
                    buy_time=datetime.now(),
                    position_active=PositionState.CO_VI_THE.value,
                    trade_status=labels.TRADE_STATUS_OPEN,
                )
        except Exception as exc:
            print(f"Loi khi tao lenh mua: {exc}")
            return None

    @staticmethod
    async def sell(coin_symbol: str, interval: str, amount: float):
        async with in_transaction():
            obj = (
                await SellBuy.filter(
                    coin_symbol=coin_symbol,
                    interval=interval,
                    trade_status__in=[labels.TRADE_STATUS_OPEN],
                )
                .order_by("-modify_time")
                .first()
            )
            if not obj or obj.buy_price is None:
                raise ValueError("Khong the ban khi chua mua")

            obj.sell_price = amount
            obj.sell_time = datetime.now()
            obj.position_active = PositionState.KHONG_VI_THE.value
            obj.profit = SellBuyRepo.calculate_profit_percentage(obj.buy_price, obj.sell_price)
            obj.trade_status = labels.TRADE_STATUS_CLOSED
            await obj.save()
            return obj

    @staticmethod
    def calculate_profit_percentage(buy_price: float, current_price: float) -> float:
        return common_utils.calculate_profit_percentage(buy_price, current_price)

    @staticmethod
    async def get_profit_price_current(sell_buy: SellBuy, current_price: float) -> float:
        if sell_buy and sell_buy.buy_price:
            return SellBuyRepo.calculate_profit_percentage(sell_buy.buy_price, current_price)
        return 0.0

    @staticmethod
    async def check_other_current_position(
        coin_symbol: str, interval: str, position_suggest: PositionState
    ) -> bool:
        obj = await SellBuy.filter(coin_symbol=coin_symbol, interval=interval).first()
        return bool(obj and obj.position_active == position_suggest.value)

    @staticmethod
    async def update_max_profit(sell_buy: SellBuy, current_profit: float) -> bool:
        if sell_buy and sell_buy.trade_status in [labels.TRADE_STATUS_OPEN]:
            sell_buy.max_profit = max(sell_buy.max_profit, current_profit)
            sell_buy.current_profit = current_profit
            await sell_buy.save()
            return True
        return False

    @staticmethod
    async def update_current_profit(sell_buy: SellBuy, current_price: float) -> bool:
        if sell_buy and sell_buy.trade_status in [labels.TRADE_STATUS_OPEN]:
            sell_buy.current_price = current_price
            sell_buy.current_profit = SellBuyRepo.calculate_profit_percentage(
                sell_buy.buy_price, current_price
            )
            sell_buy.max_profit = max(sell_buy.max_profit, sell_buy.current_profit)
            await sell_buy.save()
            return True
        return False