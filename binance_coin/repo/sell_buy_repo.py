from datetime import datetime
from binance_coin.enums.position_state import PositionState
from binance_coin.models.sell_buy import SellBuy
import binance_coin.constants.labels as labels
import binance_coin.utils.common as common_utils

class SellBuyRepo:
    """
    Repository/service cho các thao tác logic trên SellBuy ORM (Tortoise)
    """
    @staticmethod
    async def get_by_symbol_interval(coin_symbol: str, interval: str) -> SellBuy:
        return await SellBuy.filter(coin_symbol=coin_symbol, interval=interval).order_by('-modify_time').first()

    # Lấy đối tượng SellBuy theo coin_symbol và interval, chỉ lấy những đối tượng đang mở
    @staticmethod
    async def get_by_symbol_interval_stable(coin_symbol: str, interval: str) -> SellBuy:
        """
        Lấy đối tượng SellBuy theo coin_symbol và interval, chỉ lấy những đối tượng đang mở

        Args:
            coin_symbol (str): Tên cặp coin (ví dụ: 'BTCUSDT')
            interval (str): Khoảng thời gian nến (ví dụ: '1m', '5m', '15m', '1h')

        Returns:
            SellBuy: Đối tượng SellBuy nếu tìm thấy, ngược lại trả về None
        """
        return await SellBuy.filter(coin_symbol=coin_symbol, interval=interval, trade_status__in=[labels.TRADE_STATUS_OPEN]).order_by('-modify_time').first()

    @staticmethod
    async def buy(coin_symbol: str, interval: str, amount: float):
        try:
            obj = await SellBuy.filter(coin_symbol=coin_symbol, interval=interval, trade_status=labels.TRADE_STATUS_OPEN).order_by('-modify_time').first()
            if obj :
                obj.trade_status = labels.TRADE_STATUS_BY_PASS
                await obj.save()
            result = await SellBuy.create(
                coin_symbol=coin_symbol,
                interval=interval,
                buy_price=amount,
                buy_time=datetime.now(),
                position_active=PositionState.CO_VI_THE.value,
                trade_status=labels.TRADE_STATUS_OPEN
            )
        except Exception as e:
            print(f"❌ Lỗi khi tạo lệnh mua: {e}")
            return None
        return result

    @staticmethod
    async def sell(coin_symbol: str, interval: str, amount: float):
        obj = await SellBuy.filter(
            coin_symbol=coin_symbol,
            interval=interval,
            trade_status__in=[labels.TRADE_STATUS_OPEN],

        ).order_by('-modify_time').first()
        if not obj or obj.buy_price is None:
            raise ValueError("Không thể bán khi chưa mua")
        obj.sell_price = amount
        obj.sell_time = datetime.now()
        obj.position_active = PositionState.KHONG_VI_THE.value
        obj.profit = ((obj.sell_price / obj.buy_price) - 1) * 100
        obj.trade_status = labels.TRADE_STATUS_CLOSED
        await obj.save()
        return obj

    @staticmethod
    async def get_profit_price_current(coin_symbol: str, interval: str, current_price: float) -> float:
        obj = await SellBuy.filter(coin_symbol=coin_symbol, interval=interval).first()
        if obj and obj.buy_price:
            return (current_price / obj.buy_price - 1.0) * 100.0
        return 0.0
    
    @staticmethod
    async def get_profit_price_current(coin_symbol: SellBuy, current_price: float) -> float:
        if coin_symbol and coin_symbol.buy_price:
            return (current_price / coin_symbol.buy_price - 1.0) * 100.0
        return 0

    @staticmethod
    async def check_other_current_position(coin_symbol: str, interval: str, position_suggest: PositionState) -> bool:
        obj = await SellBuy.filter(coin_symbol=coin_symbol, interval=interval).first()
        return obj and obj.position_active == position_suggest.value
    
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
            sell_buy.current_profit = common_utils.calculate_profit_percentage(sell_buy.buy_price, current_price)
            sell_buy.max_profit = max(sell_buy.max_profit, sell_buy.current_profit)
            await sell_buy.save()
            return True
        return False
