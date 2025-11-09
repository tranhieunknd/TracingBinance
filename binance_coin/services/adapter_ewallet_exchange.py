import time
from binance.client import Client
from binance.exceptions import BinanceAPIException
from requests.adapters import HTTPAdapter
import requests

from binance_coin.config.env import EnvConfig
from binance_coin.utils.log_common import logger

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
        
        # # Setup logger
        # logger = logCommon.logger

        # self.client = Client(api_key, api_secret)

    def _init_binance_client(self):
        """Khởi tạo Binance client"""
        try:
            testnet=True
            if EnvConfig.ENV_VALUE() == 'production':
                testnet=False
            # Create a Session object
            session = requests.Session()

            # Create an adapter with a connection pool
            # pool_connections: The number of urllib3 connection pools to cache.
            # pool_maxsize: The maximum number of connections to save in the pool.
            # max_retries: The maximum number of retries each connection should attempt
            adapter = HTTPAdapter(pool_connections=100, pool_maxsize=100)

            # Mount the adapter to the session for both HTTP and HTTPS
            session.mount('http://', adapter)
            session.mount('https://', adapter)
            self.client = Client(self.api_key, self.api_secret, testnet=testnet, requests_params={'timeout': 60})
            # self.client.session = session

            # self.client.API_URL = 'https://testnet.binance.vision/api'
            
            # Test connection
            logger.info("✅ Ket noi Binance API thanh cong!")
            # logger.info(f"Account status: {account_info.get('accountType', 'Unknown')}")

            # >>> PHẦN CODE MỚI ĐỂ ĐỒNG BỘ THỜI GIAN <<<
            # Lấy thời gian từ máy chủ Binance
            server_time = self.client.get_server_time()['serverTime']
            # Lấy thời gian hiện tại của máy tính (tính bằng mili giây)
            local_time = int(time.time() * 1000)
            # Tính toán độ lệch
            timestamp_offset = server_time - local_time
            # Gán độ lệch này cho client, thư viện sẽ tự động áp dụng cho các request sau
            self.client.timestamp_offset = timestamp_offset
            logger.info(f"Da dong bo thoi gian voi may chu Binance. Do lech: {timestamp_offset}ms")
            # >>> KẾT THÚC PHẦN CODE MỚI <<<

            # Lấy thông tin tài khoản
            account = self.client.get_account()
            
            # Lấy tên tài khoản (account type)
            account_type = account['accountType']
            logger.info(f"Loai tai khoan: {account_type}")
            
            # Lấy permissions
            permissions = account['permissions']
            logger.info(f"Quyen: {permissions}")

            # Lấy số dư của tất cả các loại tiền
            # logger.info("=== SO DU TAI KHOAN ===")
            balances = account['balances']

            # Lấy giá hiện tại của tất cả các cặp giao dịch
            all_prices = self.client.get_all_tickers()
            price_dict = {ticker['symbol']: float(ticker['price']) for ticker in all_prices}
            
            total_value_usdt = 0.0
            # Lọc và hiển thị các loại tiền có số dư > 0
            for balance in balances:
                free = float(balance['free'])
                locked = float(balance['locked'])
                total = free + locked


                if total > 0:
                    asset = balance['asset']
                    value_in_usdt = 0.0

                    # logger.info(f"coin: {asset} - Kha dung: {free} - Dang khoa: {locked}  - Tong: {total}")

                    if asset == 'USDT':
                        # Nếu là USDT thì giá trị = số lượng
                        value_in_usdt = total
                    else:
                        # Thử tìm cặp {ASSET}USDT
                        symbol_usdt = f"{asset}USDT"
                        if symbol_usdt in price_dict:
                            value_in_usdt = total * price_dict[symbol_usdt]
                        else:
                            # Nếu không có cặp USDT, thử qua BTC hoặc ETH
                            symbol_btc = f"{asset}BTC"
                            symbol_eth = f"{asset}ETH"
                            
                            if symbol_btc in price_dict and 'BTCUSDT' in price_dict:
                                btc_value = total * price_dict[symbol_btc]
                                value_in_usdt = btc_value * price_dict['BTCUSDT']
                            elif symbol_eth in price_dict and 'ETHUSDT' in price_dict:
                                eth_value = total * price_dict[symbol_eth]
                                value_in_usdt = eth_value * price_dict['ETHUSDT']
                            else:
                                logger.warning(f"Khong tim thay gia cho {asset}")
                                
                    # Cộng vào tổng giá trị
                    total_value_usdt += value_in_usdt

            # Hiển thị tổng giá trị
            logger.info("=" * 50)
            logger.info(f"TONG GIA TRI TAI KHOAN: ${total_value_usdt:.2f} USDT")
            logger.info("=" * 50)

                    

        except (ValueError, BinanceAPIException) as e:
            logger.error(f"❌ Loi ket noi Binance API: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Loi Khong xac dinh khi ket noi API: {e}")
            raise
    
    def get_connection(self) -> Client:
        return self.client if self.client else self._init_binance_client()

    def get_balance(self, currency: str):
        try:
            balance = self.client.get_asset_balance(asset=currency)
            return balance
        except BinanceAPIException as e:
            logger.error(f"❌ Lỗi khi lấy số dư {currency}: {e}")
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
