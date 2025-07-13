# manager_trading_coin
import json
import os
from pathlib import Path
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

    # --- CÁC HÀM LƯU/TẢI TRẠNG THÁI (MỚI) ---
    def save_state(self):
        """Lưu từ điển trạng thái vào một file JSON."""
        self.logger.info(self.__file_path)
        if self.__file_path is None :
            return

        # if not os.path.isfile(self.__file_path):
        #     # Tạo thư mục nếu chưa tồn tại
        #     Path(self.__file_path).touch(exist_ok=True)
            
        try:
            # Tạo thư mục nếu chưa tồn tại
            self.logger.info(self.__file_path)
            # Lấy đường dẫn thư mục
            dir_path = os.path.dirname(self.__file_path)
            
            # Chỉ tạo thư mục nếu file không ở thư mục hiện tại
            if dir_path:  # dir_path = '' cho file ở thư mục hiện tại
                os.makedirs(dir_path, exist_ok=True)

            # Convert SellBuy objects to dictionaries
            serializable_data = {}
            for coin_symbol, sell_buy_obj in self.__manager_trading_coin.items():
                if isinstance(sell_buy_obj, SellBuy):
                    serializable_data[coin_symbol] = sell_buy_obj.to_dict()
                else:
                    serializable_data[coin_symbol] = sell_buy_obj

            with open(self.__file_path, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, indent=4, ensure_ascii=False)

            self.logger.info(f"Đa luu trang thai vao file: {self.__file_path}")
        except Exception as e:
            self.logger.error(f"Loi khi luu trang thai: {e}")

    def load_state(self) -> dict:
        """Tải trạng thái từ một file JSON. Nếu file không tồn tại, trả về trạng thái mặc định."""
        if self.__file_path is None:
            return {}

        try:
            if not os.path.isfile(self.__file_path) or os.path.getsize(self.__file_path) == 0:
                return {}

            with open(self.__file_path, 'r') as f:
                content = f.read().strip()
                # Kiểm tra file rỗng
                if not content:
                    return {}

                state_data = json.loads(content)

                # Convert dictionaries back to SellBuy objects
                loaded_data = {}
                for coin_symbol, data in state_data.items():
                    if isinstance(data, dict) and "coin_symbol" in data:
                        loaded_data[coin_symbol] = SellBuy.from_dict(data)
                    else:
                        loaded_data[coin_symbol] = data

                self.logger.info(
                    f"Da tai trang thai tu file: {self.__file_path} - Du lieu: {state_data}")
                return loaded_data

        except FileNotFoundError:
            self.logger.warning(
                f"Khong tim thay file trang thai. Bat dau voi trang thai mac dinh.")
            return {'position_active': False}
        except json.JSONDecodeError as e:
            print(f"Loi decode JSON: {e}")
            return {}
        except Exception as e:
            self.logger.error(
                f"Loi khi tai trang thai, su dung trang thai mac dinh: {e}")
            return {'position_active': False}
