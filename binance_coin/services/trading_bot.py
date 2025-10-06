# -*- coding: utf-8 -*-
import os
import time
import sys
from typing import Optional, Tuple
from dotenv import load_dotenv
import pandas as pd
from binance.client import Client
from binance.exceptions import BinanceAPIException
import concurrent.futures
import asyncio
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor
import datetime
from opentelemetry.context import get_current, attach
from opentelemetry import trace
from binance_coin.config.env import EnvConfig
from apscheduler.executors.asyncio import AsyncIOExecutor
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from binance_coin.constants import labels
from binance_coin.services.adapter_ewallet_exchange import AdapterEwalletExchange



# Fix console output buffering and encoding
sys.stdout.reconfigure(line_buffering=True, encoding='utf-8')
sys.stderr.reconfigure(line_buffering=True, encoding='utf-8')
os.environ['PYTHONIOENCODING'] = 'utf-8'

from binance_coin.models.sell_buy import SellBuy
from binance_coin.enums.position_state import PositionState
import binance_coin.utils.log_common as logCommon
from binance_coin.repo.sell_buy_repo import SellBuyRepo

class TradingBot:
    """
    Trading Bot class để quản lý tất cả logic trading
    """
    
    def __init__(self):
        """Khởi tạo bot với cấu hình từ environment variables"""
        load_dotenv()
        
        # Setup logger
        self.logger = logCommon.getLog(__name__)
        
        # Load configuration
        self._load_config()
        
        # Initialize Binance client
        try:
            self.adapter = AdapterEwalletExchange()
            self.client = self.adapter.get_client_ewallet()
        except (ValueError, BinanceAPIException) as e:
            self.logger.error(f"❌ Loi ket noi Binance API: {e}")
            raise
        except Exception as e:
            self.logger.error(f"❌ Loi Khong xac dinh khi ket noi API: {e}")
            raise
        
        # Bot state
        self.is_running = True

        # Xóa quản lý trạng thái file
        # Khoi tao quan li coin
        # self.management_coin = ManagementCoin(self.file_state)
        
    def _load_config(self):
        """Load configuration từ environment variables"""
        self.api_key = EnvConfig.API_KEY_VALUE()
        self.secret_key = EnvConfig.SECRET_KEY_VALUE()
        
        if not self.api_key or self.api_key == 'YOUR_API_KEY':
            raise ValueError("API_KEY chưa được cấu hình trong file .env")
            
        self.coin_symbol = EnvConfig.COIN_SYMBOL_VALUE()
        coin_symbol_list_str = EnvConfig.COIN_LIST_SYMBOL_VALUE()
        self.coin_symbol_list = [symbol.strip() for symbol in coin_symbol_list_str.split('|') if symbol.strip()]
        
        self.time_interval = EnvConfig.COIN_TIME_INTERVAL_VALUE()
        self.sleep_interval = EnvConfig.COIN_SLEEP_INTERVAL_VALUE()

        self.coin_multi_intervals = EnvConfig.COIN_MULTI_INTERVALS_VALUE()
        
        self.logger.info(f"Cau hinh loaded: {len(self.coin_symbol_list)} coins, interval: {self.time_interval}")

        self.file_state = EnvConfig.STATE_FILE_VALUE()
    
    def get_historical_data(self, symbol: str, interval: str, lookback: str = "5 days ago UTC") -> Optional[pd.DataFrame]:
        """
        Lấy dữ liệu lịch sử với error handling tốt hơn
        """
        try:
            self.logger.debug(f"📊 Đang tải dữ liệu lịch sử cho {symbol}...")

            klines = self.client.get_historical_klines(symbol, interval, lookback)

            if not klines:
                self.logger.warning(f"⚠️ Khong có dữ liệu cho {symbol}")
                return None
                
            df = pd.DataFrame(klines, columns=[
                'open_time', 'open', 'high', 'low', 'close', 'volume', 
                'close_time', 'quote_asset_volume', 'number_of_trades', 
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])
            
            # Chỉ lấy các cột cần thiết
            df = df[['open_time', 'close']].copy()
            df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
            df['close'] = pd.to_numeric(df['close'], errors='coerce')
            
            # Remove any NaN values
            df.dropna(inplace=True)
            
            self.logger.debug(f"✅ Tải thành công {len(df)} dòng dữ liệu cho {symbol}")
            return df
            
        except BinanceAPIException as e:
            self.logger.error(f"❌ Lỗi Binance API cho {symbol}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"❌ Lỗi Khong xác định khi tải dữ liệu {symbol}: {e}")
            return None
    
    def calculate_moving_averages(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Tính toán các đường trung bình động
        """
        try:
            if len(df) < 25:
                self.logger.warning("⚠️ Khong đủ dữ liệu để tính MA25")
                return None
                
            df = df.copy()
            df['MA7'] = df['close'].rolling(window=7).mean()
            df['MA25'] = df['close'].rolling(window=25).mean()
            df.dropna(inplace=True)
            df.reset_index(drop=True, inplace=True)
            
            return df
            
        except Exception as e:
            self.logger.error(f"❌ Lỗi khi tính MA: {e}")
            return None

    # Phân tích kỹ thuật và đưa ra tín hiệu giao dịch
    async def analyze_and_signal(self, symbol: str, interval: str, current_coin_item: SellBuy, ) -> Tuple[PositionState, float]:
        """
        Phân tích kỹ thuật và đưa ra tín hiệu giao dịch
        Args:
            symbol (str): Tên cặp coin (ví dụ: 'BTCUSDT')
            interval (str): Khoảng thời gian nến (ví dụ: '1m', '5m', '15m', '1h')
            current_coin_item (SellBuy): Đối tượng SellBuy hiện tại của coin
        Returns:
            Tuple[PositionState, float]: Trạng thái vị thế đề xuất (MUA, BÁN, KHÔNG VỊ THẾ) và giá đề xuất để mua hoặc bán
        """
        try:
            current_position: PositionState = current_coin_item.position_active if current_coin_item else PositionState.KHONG_VI_THE.value
            # Lấy dữ liệu
            df = self.get_historical_data(symbol, interval)
            if df is None:
                return PositionState.NONE, 0
                
            # Tính MA
            df = self.calculate_moving_averages(df)
            if df is None or len(df) < 3:
                self.logger.warning(f"⚠️ Khong đủ dữ liệu để phân tích {symbol}")
                return PositionState.NONE, 0
            
            # Lấy thông tin giá mới nhất
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            
            # Lấy dữ liệu candle cuối và trước đó
            last_candle = df.iloc[-1]
            previous_candle = df.iloc[-2]
            current_price = float(ticker['price'])
            
            # Log thong tin phan tich (English only)
            position_status = "HAS_POSITION" if current_position == PositionState.CO_VI_THE.value else "NO_POSITION"
            self.logger.info(f"{symbol}-{interval} => Analysis | Status: {position_status} | Price: {current_price:.4f} | MA7: {last_candle['MA7']:.4f} | MA25: {last_candle['MA25']:.4f}")
            # Logic tín hiệu MUA
            ma_crossover_buy = (
                previous_candle['MA7'] < previous_candle['MA25'] and 
                last_candle['MA7'] > last_candle['MA25']
            )
            
            ma7_rising = last_candle['MA7'] > previous_candle['MA7'] and last_candle['MA7'] < current_price
            if ma_crossover_buy and ma7_rising and current_position != PositionState.CO_VI_THE.value:
                self.logger.info("=" * 60)
                self.logger.info(f"BUY SIGNAL: {symbol} - {interval} | Price: {current_price:.4f}")
                self.logger.info(f"Reason: MA7 crosses above MA25 and MA7 rising")
                self.logger.info(f"Signal price: {current_price:.4f}")
                self.logger.info("=" * 60)
                sys.stdout.flush()
                return PositionState.CO_VI_THE, current_price
            
            # Logic tín hiệu BÁN

            # cat loi -1% va cắt lãi 2%
            if current_position == PositionState.CO_VI_THE.value:
                buy_price = current_coin_item.buy_price
                max_profit = current_coin_item.max_profit
                if buy_price:

                    profit_percent = await SellBuyRepo.get_profit_price_current(current_coin_item, current_price)

                    # Lỗ < -1%
                    if profit_percent < -1.0:
                        return PositionState.KHONG_VI_THE, current_price  # Cắt lỗ -1%
                    # Cắt lãi khi lợi nhuận giảm xuống dưới 2/3 của lợi nhuận tối đa và tối thiểu 2%
                    elif max_profit * 2 / 3 > profit_percent > 2.0:
                        self.logger.warning(f"{symbol}-{interval} => Cut profit | Current Price: {current_price:.4f} | Profit: {profit_percent:+.2f}%") 
                        return PositionState.KHONG_VI_THE, current_price  # Cắt lãi khi lợi nhuận giảm xuống dưới 2/3 của lợi nhuận tối đa và tối thiểu 2%
                    # Tự động chốt lời khi lợi nhuận > 5%
                    elif profit_percent >= 5.0:
                        self.logger.warning(f"{symbol}-{interval} => Take profit | Current Price: {current_price:.4f} | Profit: {profit_percent:+.2f}%")
                        return PositionState.KHONG_VI_THE, current_price

            # Xác dinh diem giao xuống
            ma_crossover_sell = (
                previous_candle['MA7'] > previous_candle['MA25'] and 
                last_candle['MA7'] < last_candle['MA25']
            )
            ma7_falling = last_candle['MA7'] < previous_candle['MA7']
            if ma_crossover_sell and ma7_falling and current_position == PositionState.CO_VI_THE.value:
                return PositionState.KHONG_VI_THE, current_price
            self._force_flush_logs()
            return PositionState.NONE, current_price
        except Exception as e:
            self.logger.error(f"❌ Loi khi phan tich {symbol}: {e}")
            return PositionState.NONE, 0

    # Xử lý tín hiệu giao dịch (Mua/Bán coin)
    async def process_signal(self, symbol: str, position_suggest: PositionState, price_suggest: float, item: Optional[SellBuy] = None):
        """
        Xử lý tín hiệu giao dịch
        Args:
            symbol (str): Tên cặp coin (ví dụ: 'BTCUSDT')
            position_suggest (PositionState): Trạng thái vị thế đề xuất (MUA, BÁN, KHÔNG VỊ THẾ)
            price_suggest (float): Giá đề xuất để mua hoặc bán
            item (SellBuy): Đối tượng SellBuy hiện tại của coin
        """
        try:
            interval = item.interval if item else self.time_interval
            if position_suggest == PositionState.CO_VI_THE:
                # Chỉ thực hiện mua nếu không có vị thế
                if item and item.position_active == PositionState.CO_VI_THE.value:
                    self.logger.info(f"⚠️ {symbol} already has a position, skipping buy.")
                    return
                # Đặt lệnh mua thị trường trên Binance
                # order = self.client.create_order(
                #     symbol=symbol,
                #     side='BUY',
                #     type='MARKET',
                #     quantity=item.get_quantity() if item else 1  # Sửa lại logic lấy số lượng nếu cần
                # )
                # self.logger.info(f"Đã đặt lệnh BUY MARKET cho {symbol}: {order}")
                objSellBuy: SellBuy = await SellBuyRepo.buy(symbol, interval, price_suggest)

                # Lấy thông tin giá mới nhất
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                # Định dạng giá có dấu phẩy ngăn cách hàng nghìn
                current_price = float(ticker['price'])
                current_price_str = f"{current_price:,.4f}"

                self.logger.warning(f"Executing BUY order id {objSellBuy.id} for {symbol} interval {objSellBuy.interval} at price suggest {price_suggest:.4f} and market value {current_price_str} ")

            elif position_suggest == PositionState.KHONG_VI_THE:
                if not item or item.position_active != PositionState.CO_VI_THE.value:
                    self.logger.info(f"⚠️ {symbol} does not have a position, skipping sell.")
                    return
                
                objSellBuy: SellBuy = await SellBuyRepo.sell(symbol, interval, price_suggest)

                # self.logger.info("=" * 60)
                # self.logger.info(f"SELL SIGNAL: {symbol} - {interval} | Price: {price_suggest:.4f} | Hieu quả: {objSellBuy.get_profit_price():.4f}")
                # self.logger.info(f"Reason: MA7 crosses below MA25 and MA7 falling")
                # self.logger.info(f"Signal price: {current_price:.4f}")
                # self.logger.info("=" * 60)
                # sys.stdout.flush()

                # Lấy thông tin giá mới nhất
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                # Định dạng giá có dấu phẩy ngăn cách hàng nghìn
                current_price = float(ticker['price'])
                current_price_str = f"{current_price:,.4f}"

                self.logger.warning(f"Executing SELL order for {symbol} interval {objSellBuy.interval} at price {price_suggest:.4f} and market value {current_price_str} with effective {objSellBuy.profit} ")
                
            # self.management_coin.save_state()  # Xóa lưu file
        except Exception as e:
            self.logger.error(f"Error processing signal for {symbol}: {e}")

    # Dành cho mode chay single
    async def _analyze_and_process_coin(self, symbol: str):
        from opentelemetry import trace
        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span(f"analyze_{symbol}"):
            try:
                interval = self.time_interval
                # Truy xuất trạng thái từ DB
                item = await SellBuyRepo.get_by_symbol_interval(symbol, interval)
                position_suggest, price_suggest = await self.analyze_and_signal(
                    symbol, interval, item
                )
                if position_suggest != PositionState.NONE:
                    self.process_signal(symbol, position_suggest, price_suggest, item)
            except Exception as e:
                self.logger.error(f"❌ Lỗi khi xử lý {symbol}: {e}")

    def _wrap_with_current_context(self, fn, *args, **kwargs):
        ctx = get_current()
        def wrapper(*a, **kw):
            token = attach(ctx)
            try:
                return fn(*a, **kw)
            finally:
                pass  # Không cần detach vì contextvars tự động
        return wrapper

    def run_single_cycle(self):
        """
        MODE Single Chạy một chu kỳ phân tích (song song từng coin, dùng ThreadPoolExecutor, join các task)
        """
        try:
            if not self.coin_symbol_list:
                self.logger.warning("⚠️ Danh sách coin trống!")
                return
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(10, len(self.coin_symbol_list))) as executor:
                futures = [executor.submit(self._wrap_with_current_context(self._analyze_and_process_coin), symbol) for symbol in self.coin_symbol_list]
                # Join tất cả task, đảm bảo hoàn thành trước khi tiếp tục
                for future in concurrent.futures.as_completed(futures):
                    future.result()
        except Exception as e:
            self.logger.error(f"❌ Lỗi trong chu kỳ phân tích: {e}")

    # Dùng cho mode multi
    async def _interval_job(self, interval, sleep_time):
        from opentelemetry.context import get_current, attach
        ctx = get_current()
        for symbol in self.coin_symbol_list:
            try:
                token = attach(ctx)
                try:
                    # Truy xuất trạng thái từ DB
                    item : SellBuy = None
                    item = await SellBuyRepo.get_by_symbol_interval_stable(symbol, interval)
                    if not item:
                        # Khởi tạo đối tượng mới sellbuy cho item
                        item = SellBuy(
                            coin_symbol=symbol,
                            interval=interval,
                        )
                    position_suggest, price_suggest = await self.analyze_and_signal(symbol, interval, item)

                    # Cập nhật lợi nhuận tối đa
                    if item:
                        if item.trade_status == labels.TRADE_STATUS_INIT:
                            profit_percent = await SellBuyRepo.get_profit_price_current(item, price_suggest)
                            await SellBuyRepo.update_max_profit(item, profit_percent)

                    # TEST fix tạm lenh neu co vi the
                    # await SellBuyRepo.buy(symbol, item.interval, price_suggest)

                    # Xử lý tín hiệu nếu có (thực hiện lệnh mua/bán)
                    if position_suggest != PositionState.NONE:
                        await self.process_signal(symbol, position_suggest, price_suggest, item)
                    else:
                        self.logger.info(f"No action for {symbol} at this time.")
                        # Test tự động mua nếu không có vị thế
                        # await self.process_signal(symbol, PositionState.CO_VI_THE, price_suggest, item)
                finally:
                    pass  # Không cần detach
            except Exception as e:
                self.logger.error(f"[Interval {interval}] Loi khi xu ly {symbol}: {e}")
        self.logger.info(f"[Interval {interval}] Waiting {sleep_time} seconds for next job...")
        self._force_flush_logs()

    async def run(self):
        """
        Chạy bot chính với chế độ single hoặc multi (APScheduler)
        """
        self.logger.info("=" * 50)
        self.logger.info("STARTING TRADING BOT")
        self.logger.info(f"Coin list: {', '.join(self.coin_symbol_list)}")
        mode = EnvConfig.MODE_VALUE().lower()
        if mode == 'multi':
            multi_intervals = self.coin_multi_intervals
            if multi_intervals is None:
                self.logger.error("COIN_MULTI_INTERVALS not set, cannot run in multi mode.")
                return
            interval_sleep_map = {}

            # await SellBuyRepo.buy("RVNUSDT", "5m", 0.01286)
            for pair in multi_intervals.split('|'):
                if ':' in pair:
                    interval, sleep = pair.split(':', 1)
                    interval_sleep_map[interval.strip()] = int(sleep.strip())
            
            self.logger.info(f"Multi-interval config: {interval_sleep_map}")
            self.is_running = True
            executors = {'default': AsyncIOExecutor()}
            scheduler = AsyncIOScheduler(executors=executors, job_defaults={ 'max_instances': 30, 'coalesce': True, 'misfire_grace_time': 60 })

            for interval, sleep_time in interval_sleep_map.items():
                scheduler.add_job(
                    self._interval_job,
                    'interval',
                    [interval, sleep_time],
                    seconds=sleep_time,
                    id=f"job_{interval}",
                    next_run_time=datetime.datetime.now()  # chạy ngay khi start
                )
            scheduler.start()
            try:
                while self.is_running:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                self.logger.info("Received stop signal (Ctrl+C). Shutting down.")
                self.is_running = False
                scheduler.shutdown(wait=False)
            finally:
                self.logger.info("Trading Bot stopped.")
                # self.management_coin.save_state()  # Xóa lưu file
        else:
            # Single mode: chạy như cũ
            await self.run_mode_single()

    def run_mode_single(self):
        self.logger.info("Running in single mode.")
        cycle_count = 0
        try:
            while self.is_running:
                cycle_count += 1
                self.logger.info(f"Cycle #{cycle_count} - {time.strftime('%Y-%m-%d %H:%M:%S')}")
                self.run_single_cycle()
                self.logger.info(f"Waiting {self.sleep_interval} seconds for next cycle...")
                self._force_flush_logs()
                time.sleep(self.sleep_interval)
        except KeyboardInterrupt:
            self.logger.info("Received stop signal (Ctrl+C). Shutting down.")
            self.is_running = False
        except Exception as e:
            self.logger.critical("Critical error in main loop!", exc_info=True)
        finally:
            self.logger.info("Trading Bot stopped.")
            # self.management_coin.save_state()  # Xóa lưu file

    def _force_flush_logs(self):
        """Force flush all output buffers"""
        try:
            sys.stdout.flush()
            sys.stderr.flush()
            
            # Flush all logging handlers
            for handler in self.logger.handlers:
                if hasattr(handler, 'flush'):
                    handler.flush()
                    
            # Also flush root logger handlers
            for handler in logCommon.logging.getLogger().handlers:
                if hasattr(handler, 'flush'):
                    handler.flush()
        except Exception as e:
            print(f"Error flushing logs: {e}")

    def stop(self):
        """
        Dừng bot
        """
        self.is_running = False
        # self.management_coin.save_state()  # Xóa lưu file
        self.logger.info("🛑 Bot đang được dừng...")

