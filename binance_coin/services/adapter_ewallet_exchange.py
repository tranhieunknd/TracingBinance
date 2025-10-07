import time
from binance.client import Client
from binance.exceptions import BinanceAPIException

from binance_coin.config.env import EnvConfig

import binance_coin.utils.log_common as logCommon

class AdapterEwalletExchange:
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(AdapterEwalletExchange, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        # Chỉ khởi tạo một lần cho Singleton
        if hasattr(self, '_initialized'):
            return
        self._initialized = True

        self.api_key = EnvConfig.API_KEY_VALUE()
        self.api_secret = EnvConfig.SECRET_KEY_VALUE()
        self.client = None
        
        # Setup logger
        self.logger = logCommon.getLog(__name__)

        # self.client = Client(api_key, api_secret)

    def _init_binance_client(self):
        """Khởi tạo Binance client"""
        try:
            testnet=True
            if EnvConfig.ENV_VALUE() == 'production':
                testnet=False
            self.client = Client(self.api_key, self.api_secret, testnet=testnet)

            # self.client.API_URL = 'https://testnet.binance.vision/api'
            
            # Test connection
            self.logger.info("✅ Ket noi Binance API thanh cong!")
            # self.logger.info(f"Account status: {account_info.get('accountType', 'Unknown')}")

            # >>> PHẦN CODE MỚI ĐỂ ĐỒNG BỘ THỜI GIAN <<<
            # Lấy thời gian từ máy chủ Binance
            server_time = self.client.get_server_time()['serverTime']
            # Lấy thời gian hiện tại của máy tính (tính bằng mili giây)
            local_time = int(time.time() * 1000)
            # Tính toán độ lệch
            timestamp_offset = server_time - local_time
            # Gán độ lệch này cho client, thư viện sẽ tự động áp dụng cho các request sau
            self.client.timestamp_offset = timestamp_offset
            self.logger.info(f"Đã đồng bộ thời gian với máy chủ Binance. Độ lệch: {timestamp_offset}ms")
            # >>> KẾT THÚC PHẦN CODE MỚI <<<

            # Lấy thông tin tài khoản
            account = self.client.get_account()
            
            # Lấy tên tài khoản (account type)
            account_type = account['accountType']
            self.logger.info(f"Loai tai khoan: {account_type}")
            
            # Lấy permissions
            permissions = account['permissions']
            self.logger.info(f"Quyen: {permissions}")

            # Lấy số dư của tất cả các loại tiền
            self.logger.info("=== SO DU TAI KHOAN ===")
            balances = account['balances']
            
            # Lọc và hiển thị các loại tiền có số dư > 0
            for balance in balances:
                free = float(balance['free'])
                locked = float(balance['locked'])
                total = free + locked
                
                if total > 0:
                    asset = balance['asset']
                    self.logger.info(f"coin: {asset} - Kha dung: {free} - Dang khoa: {locked}  - Tong: {total}")

        except (ValueError, BinanceAPIException) as e:
            self.logger.error(f"❌ Loi ket noi Binance API: {e}")
            raise
        except Exception as e:
            self.logger.error(f"❌ Loi Khong xac dinh khi ket noi API: {e}")
            raise
    
    def get_connection(self) -> Client:
        return self.client if self.client else self._init_binance_client()

    def get_balance(self, currency: str):
        try:
            balance = self.client.get_asset_balance(asset=currency)
            return balance
        except BinanceAPIException as e:
            self.logger.error(f"❌ Lỗi khi lấy số dư {currency}: {e}")
            return None

    def create_transaction(self, amount: float, currency: str):
        # Logic to create a transaction
        pass

    def get_transaction_status(self, transaction_id: str):
        # Logic to get the status of a transaction
        pass

    def get_client_ewallet(self) -> Client:
        if not hasattr(self, 'client') or self.client is None:
            self._init_binance_client()
        return self.client
