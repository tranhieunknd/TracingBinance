# -*- coding: utf-8 -*-
import asyncio
import os
import sys
import time
from collections import defaultdict
from typing import Optional, Tuple

import pandas as pd
from binance.exceptions import BinanceAPIException
from dotenv import load_dotenv
from opentelemetry import trace

import binance_coin.utils.common as common_utils
import binance_coin.utils.log_common as logCommon
from binance_coin.config.env import EnvConfig
from binance_coin.enums.position_state import PositionState
from binance_coin.models.config_coin import ConfigCoin
from binance_coin.models.sell_buy import SellBuy
from binance_coin.repo.sell_buy_repo import SellBuyRepo
from binance_coin.services.adapter_ewallet_exchange import AdapterEwalletExchange


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True, encoding="utf-8")
os.environ["PYTHONIOENCODING"] = "utf-8"


class TradingBot:
    """Trading Bot class de quan ly logic trading."""

    _MA_LINE_1_WINDOW: int = 7
    _MA_LINE_2_WINDOW: int = 25
    MA_LINE_1_NAME: str = f"MA{_MA_LINE_1_WINDOW}"
    MA_LINE_2_NAME: str = f"MA{_MA_LINE_2_WINDOW}"
    _job_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    def __init__(self, adapter=None, client=None, logger=None):
        load_dotenv()
        self._logger = logger or logCommon.getLog(__name__)
        self._load_config()

        if client is not None:
            self.adapter = adapter
            self.client = client
            return

        try:
            self.adapter = adapter or AdapterEwalletExchange()
            self.client = self.adapter.get_client_ewallet()
        except (ValueError, BinanceAPIException) as exc:
            self._logger.error(f"Loi ket noi Binance API: {exc}")
            raise
        except Exception as exc:
            self._logger.error(f"Loi khong xac dinh khi ket noi API: {exc}")
            raise

    def _load_config(self):
        coin_symbol_list_str = EnvConfig.COIN_LIST_SYMBOL_VALUE().replace(",", "|")
        self.coin_symbol_list = [
            symbol.strip() for symbol in coin_symbol_list_str.split("|") if symbol.strip()
        ]
        self.sleep_interval = EnvConfig.COIN_SLEEP_INTERVAL_VALUE()
        self.coin_multi_intervals = EnvConfig.COIN_MULTI_INTERVALS_VALUE()
        self.is_running = True

    def get_historical_data(
        self, symbol: str, interval: str, lookback: str = "5 days ago UTC"
    ) -> Optional[pd.DataFrame]:
        try:
            klines = self.client.get_historical_klines(symbol, interval, lookback)
            if not klines:
                self._logger.warning(f"Khong co du lieu cho {symbol}")
                return None

            df = pd.DataFrame(
                klines,
                columns=[
                    "open_time",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                    "close_time",
                    "quote_asset_volume",
                    "number_of_trades",
                    "taker_buy_base_asset_volume",
                    "taker_buy_quote_asset_volume",
                    "ignore",
                ],
            )
            df = df[["open_time", "close"]].copy()
            df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
            df["close"] = pd.to_numeric(df["close"], errors="coerce")
            df.dropna(inplace=True)
            return df
        except BinanceAPIException as exc:
            self._logger.error(f"Loi Binance API cho {symbol}: {exc}")
            return None
        except Exception as exc:
            self._logger.error(f"Loi khong xac dinh khi tai du lieu {symbol}: {exc}")
            return None

    def calculate_moving_averages(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        try:
            if len(df) < TradingBot._MA_LINE_2_WINDOW:
                self._logger.warning(
                    f"Khong du du lieu de tinh MA{TradingBot._MA_LINE_2_WINDOW}"
                )
                return None

            df = df.copy()
            df[self.MA_LINE_1_NAME] = df["close"].rolling(window=self._MA_LINE_1_WINDOW).mean()
            df[self.MA_LINE_2_NAME] = df["close"].rolling(window=self._MA_LINE_2_WINDOW).mean()
            df.dropna(inplace=True)
            df.reset_index(drop=True, inplace=True)
            return df
        except Exception as exc:
            self._logger.error(f"Loi khi tinh MA: {exc}")
            return None

    async def analyze_and_signal(
        self,
        coin_config: ConfigCoin,
        current_position: PositionState,
        buy_price: float,
        max_profit: float,
    ) -> Tuple[PositionState, float]:
        symbol = coin_config.coin_symbol
        interval = coin_config.interval_type
        try:
            df = self.get_historical_data(symbol, interval)
            if df is None:
                return PositionState.NONE, 0.0

            df = self.calculate_moving_averages(df)
            if df is None or len(df) < 2:
                self._logger.warning(f"Khong du du lieu de phan tich {symbol}")
                return PositionState.NONE, 0.0

            ticker = self.client.get_symbol_ticker(symbol=symbol)
            last_candle = df.iloc[-1]
            previous_candle = df.iloc[-2]
            current_price = float(ticker["price"])

            line_1_last_candle = last_candle[self.MA_LINE_1_NAME]
            line_2_last_candle = last_candle[self.MA_LINE_2_NAME]
            line_1_previous_candle = previous_candle[self.MA_LINE_1_NAME]
            line_2_previous_candle = previous_candle[self.MA_LINE_2_NAME]

            ma_crossover_buy = (
                line_1_previous_candle < line_2_previous_candle
                and line_1_last_candle > line_2_last_candle
            )
            ma7_rising = (
                line_1_last_candle > line_1_previous_candle
                and line_1_last_candle < current_price
            )
            if ma_crossover_buy and ma7_rising and current_position != PositionState.CO_VI_THE.value:
                return PositionState.CO_VI_THE, current_price

            if current_position == PositionState.CO_VI_THE.value and buy_price:
                max_profit_config = coin_config.max_profit
                profit_percent = common_utils.calculate_profit_percentage(
                    buy_price, current_price
                )
                if max_profit_config and profit_percent > max_profit_config:
                    return PositionState.KHONG_VI_THE, current_price
                if profit_percent < -1.0:
                    return PositionState.KHONG_VI_THE, current_price
                if max_profit * 2 / 3 > profit_percent > 2.0:
                    return PositionState.KHONG_VI_THE, current_price
                if max_profit_config == 0 and profit_percent >= 10.0:
                    return PositionState.KHONG_VI_THE, current_price

            ma_crossover_sell = (
                line_1_previous_candle > line_2_previous_candle
                and line_1_last_candle < line_2_last_candle
            )
            ma7_falling = line_1_last_candle < line_1_previous_candle
            if ma_crossover_sell and ma7_falling and current_position == PositionState.CO_VI_THE.value:
                return PositionState.KHONG_VI_THE, current_price

            self._force_flush_logs()
            return PositionState.NONE, current_price
        except Exception as exc:
            self._logger.error(f"Loi khi phan tich {symbol}: {exc}")
            return PositionState.NONE, 0.0

    async def process_signal(
        self,
        symbol: str,
        interval: str,
        position_suggest: PositionState,
        price_suggest: float,
    ):
        item: SellBuy = await SellBuyRepo.get_by_symbol_interval_stable(symbol, interval)

        try:
            if position_suggest == PositionState.CO_VI_THE:
                if item:
                    self._logger.info(f"{symbol} already has a position, skipping buy.")
                    return

                obj_sell_buy: SellBuy = await SellBuyRepo.buy(symbol, interval, price_suggest)
                if obj_sell_buy is None:
                    self._logger.error(f"Buy order for {symbol}-{interval} was not persisted.")
                    return

                ticker = self.client.get_symbol_ticker(symbol=symbol)
                current_price = float(ticker["price"])
                self._logger.warning(
                    f"Executing BUY order id {obj_sell_buy.id} for {symbol} interval {obj_sell_buy.interval} at price suggest {price_suggest:.4f} and market value {current_price:,.4f}"
                )

            elif position_suggest == PositionState.KHONG_VI_THE:
                if not item:
                    self._logger.info(f"{symbol} does not have a position, skipping sell.")
                    return

                obj_sell_buy = await SellBuyRepo.sell(symbol, interval, price_suggest)
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                current_price = float(ticker["price"])
                self._logger.warning(
                    f"Executing SELL order for {symbol} interval {obj_sell_buy.interval} at price {price_suggest:.4f} and market value {current_price:,.4f} with effective {obj_sell_buy.profit}"
                )
        except Exception as exc:
            self._logger.error(f"Error processing signal for {symbol}: {exc}")

    def _lock_key(self, coin_config: ConfigCoin) -> str:
        return f"{coin_config.coin_symbol}:{coin_config.interval_type}"

    async def process_coin_job(self, coin_config: ConfigCoin):
        tracer = trace.get_tracer(__name__)
        with tracer.start_as_current_span(
            f"job_{coin_config.coin_symbol}_{coin_config.interval_type}"
        ):
            symbol, interval = coin_config.coin_symbol, coin_config.interval_type
            lock = self._job_locks[self._lock_key(coin_config)]
            async with lock:
                self._logger.debug(
                    f"Check coin: {symbol} - {interval} at {coin_config.last_checked_time}"
                )
                try:
                    item: SellBuy = await SellBuyRepo.get_by_symbol_interval_stable(
                        symbol, interval
                    )
                    current_position = (
                        item.position_active if item else PositionState.KHONG_VI_THE.value
                    )
                    buy_price = item.buy_price if item else 0
                    max_profit = item.max_profit if item else 0

                    position_suggest, price_suggest = await self.analyze_and_signal(
                        coin_config, current_position, buy_price, max_profit
                    )

                    if item and price_suggest:
                        await SellBuyRepo.update_current_profit(item, price_suggest)

                    if position_suggest != PositionState.NONE:
                        await self.process_signal(
                            symbol, interval, position_suggest, price_suggest
                        )
                except Exception as exc:
                    self._logger.error(f"Loi khi xu ly {symbol}: {exc}")

    async def _interval_job(self, interval, sleep_time):
        for symbol in self.coin_symbol_list:
            try:
                coin_config = ConfigCoin(
                    coin_symbol=symbol,
                    interval_type=interval,
                    last_checked_time=None,
                )
                await self.process_coin_job(coin_config)
            except Exception as exc:
                self._logger.error(f"[Interval {interval}] Loi khi xu ly {symbol}: {exc}")
        self._logger.info(f"[Interval {interval}] Waiting {sleep_time} seconds for next job...")
        self._force_flush_logs()

    async def run(self):
        self._logger.info("=" * 50)
        self._logger.info("STARTING TRADING BOT")
        self._logger.info(f"Coin list: {', '.join(self.coin_symbol_list)}")
        mode = EnvConfig.MODE_VALUE().lower()
        if mode == "multi":
            self._logger.info("Running in multi mode with APScheduler.")
            interval_sleep_map = {}
            for pair in self.coin_multi_intervals.split("|"):
                if ":" in pair:
                    interval, sleep = pair.split(":", 1)
                    interval_sleep_map[interval.strip()] = int(sleep.strip())

            while self.is_running:
                for interval, sleep_time in interval_sleep_map.items():
                    await self._interval_job(interval, sleep_time)
                await asyncio.sleep(1)
        else:
            await self.run_mode_single()

    async def run_mode_single(self):
        self._logger.info("Running in single mode.")
        cycle_count = 0
        try:
            while self.is_running:
                cycle_count += 1
                self._logger.info(
                    f"Cycle #{cycle_count} - {time.strftime('%Y-%m-%d %H:%M:%S')}"
                )
                await self._interval_job(
                    EnvConfig.COIN_TIME_INTERVAL_VALUE(), self.sleep_interval
                )
                self._logger.info(
                    f"Waiting {self.sleep_interval} seconds for next cycle..."
                )
                self._force_flush_logs()
                await asyncio.sleep(self.sleep_interval)
        except KeyboardInterrupt:
            self._logger.info("Received stop signal (Ctrl+C). Shutting down.")
            self.is_running = False
        finally:
            self._logger.info("Trading Bot stopped.")

    def _force_flush_logs(self):
        try:
            sys.stdout.flush()
            sys.stderr.flush()
            for handler in self._logger.handlers:
                if hasattr(handler, "flush"):
                    handler.flush()
            for handler in logCommon.logging.getLogger().handlers:
                if hasattr(handler, "flush"):
                    handler.flush()
        except Exception as exc:
            print(f"Error flushing logs: {exc}")