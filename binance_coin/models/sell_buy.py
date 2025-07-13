from datetime import datetime

from binance_coin.enums.position_state import PositionState


class SellBuy:

    def __init__(self, coin_symbol, interval: str, sell_time: datetime = None, sell_price: float = None, buy_time: datetime = None, buy_price: float = None, position_active: PositionState = PositionState.KHONG_VI_THE, profit: float = 0):
        self.__coin_symbol = coin_symbol
        self.__sell_time = sell_time
        self.__sell_price = sell_price  # Giá bán
        self.__buy_time = buy_time
        self.__buy_price = buy_price  # Giá mua
        self.__position_active = position_active # type: ignore
        self.__profit: float = profit
        self.__interval: str = interval

    def __str__(self):
        return (f"Sell at {self.__sell_time}, Price: {self.__sell_price}\n"
                f"Buy at {self.__buy_time}, Price: {self.__buy_price}")

    # def is_buy(self) -> bool:
    #     return self.__buy_time is None

    # def is_sell(self) -> bool:
    #     return self.__sell_time is None

    def buy(self, amount: float) -> None:
        self.__buy_price = amount
        self.__buy_time = datetime.now()
        self.__position_active = PositionState.CO_VI_THE

    def sell(self, amount: float) -> None:
        """Cập nhật trạng thái khi Bán COIN"""
        if self.__buy_price is None:
            raise ValueError("Không thể bán khi chưa mua")

        self.__sell_price = amount
        self.__sell_time = datetime.now()
        self.__position_active = PositionState.KHONG_VI_THE
        self.__profit = ((self.__sell_price / self.__buy_price) - 1) * 100

    def get_buy_price(self) -> float:
        """ Lấy giá mua """
        return self.__buy_price
    
    def get_profit_price(self) -> float:
        """ So sánh về giá khi không còn vị thế (Chốt lãi) """
        return self.__profit
    
    def get_profit_price_current(self, curennt_price: float) -> float:
        """ Tính toán lợi nhuận dựa trên giá hiện tại """
        return (curennt_price / self.__buy_price - 1) * 100 if self.__buy_price else 0

    def get_interval(self) -> str:
        """ Lấy khoảng thời gian nến """
        return self.__interval
    
    def check_other_current_position(self, position_suggest: PositionState) -> bool:
        """ Truyền vào trạng thái tool suggest. Kiểm tra xem có khác vị the hiện tại không """
        return self.__position_active == position_suggest

    def get_position(self) -> PositionState:
        return self.__position_active

    # ADD: Method to_dict để serialize
    def to_dict(self):
        """Convert object thành dictionary để lưu JSON"""
        return {
            "coin_symbol": self.__coin_symbol,
            "sell_time": self.__sell_time.isoformat() if self.__sell_time else None,
            "sell_price": self.__sell_price,
            "buy_time": self.__buy_time.isoformat() if self.__buy_time else None,
            "buy_price": self.__buy_price,
            "position_active": self.__position_active.name,
            "profit": self.__profit,
            "interval": self.__interval

        }

    # ADD: Method from_dict để deserialize
    @classmethod
    def from_dict(cls, data) :
        """Tạo object từ dictionary"""
        sell_time = datetime.fromisoformat(
            data["sell_time"]) if data.get("sell_time") else None
        buy_time = datetime.fromisoformat(
            data["buy_time"]) if data.get("buy_time") else None

        return cls(
            coin_symbol=data["coin_symbol"],
            interval=data.get("interval", ""),  # Provide default if missing
            sell_time=sell_time,
            sell_price=data.get("sell_price"),
            buy_time=buy_time,
            buy_price=data.get("buy_price"),
            position_active=PositionState[data.get(
                "position_active", "KHONG_VI_THE")],
            profit=data.get("profit", 0)
        )
