# manager_trading_coin
# File này không còn cần thiết khi đã chuyển sang lưu DB qua ORM
# Nếu các service khác không dùng, có thể xóa toàn bộ nội dung hoặc xóa file này.

from binance_coin.models.sell_buy import SellBuy
import binance_coin.utils.log_common as logCommon

manager_trading_coin = {}


class ManagementCoin(object):
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(ManagementCoin, cls).__new__(cls)
        return cls._instance

    def __init__(self, file_path: str = None) -> None:
        # Chỉ khởi tạo một lần cho Singleton
        if hasattr(self, '_initialized'):
            return
        self._initialized = True

        # Setup logger
        self.logger = logCommon.getLog(__name__)
        self.__file_path = file_path
        self.__manager_trading_coin = self.load_state()

    # @staticmethod
    def get_item_coin(self, coin_symbol:str, interval: str = "") -> SellBuy:
        """Lấy hoặc tạo mới SellBuy object cho coin
        Args:
            coin_symbol (str): Tên cặp coin (ví dụ: 'BTCUSDT')
            interval (str): Khoảng thời gian nến (ví dụ: '1m', '5m', '15m', '1h')
        Returns:
                SellBuy: Đối tượng SellBuy cho coin_symbol và interval trong manager_trading_coin"""
        exten_key = coin_symbol + ("_" + interval if interval else "")
        if not exten_key in self.__manager_trading_coin:
            self.__manager_trading_coin[exten_key] = SellBuy(coin_symbol=coin_symbol, interval=interval)
        return self.__manager_trading_coin[exten_key]
