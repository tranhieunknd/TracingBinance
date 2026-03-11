import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.services.trading_bot import TradingBot
from binance_coin.strategies.registry import get_strategy


class TradingBotSignalTests(unittest.IsolatedAsyncioTestCase):
    def make_bot(self):
        client = MagicMock()
        client.get_symbol_ticker.return_value = {"price": "103"}
        logger = MagicMock()
        return TradingBot(client=client, logger=logger), client

    async def test_current_ma_strategy_returns_buy_on_ma_crossover(self):
        bot, _ = self.make_bot()
        bot.strategy_name = "current_ma"
        bot.strategy = get_strategy("current_ma")
        coin_config = SimpleNamespace(coin_symbol="BTCUSDT", interval_type="15m", max_profit=0)
        df = pd.DataFrame(
            {
                "open_time": pd.date_range("2025-01-01", periods=3, freq="min"),
                "open": [100.0, 100.5, 101.0],
                "high": [100.5, 101.2, 102.5],
                "low": [99.5, 100.2, 100.8],
                "close": [100.0, 101.0, 102.0],
                "volume": [1000, 1100, 1200],
                "MA7": [98.0, 99.0, 101.0],
                "MA25": [100.0, 100.0, 100.0],
            }
        )
        bot.get_historical_data = MagicMock(return_value=df)
        bot.prepare_market_data = MagicMock(return_value=df)

        state, price = await bot.analyze_and_signal(
            coin_config,
            PositionState.KHONG_VI_THE.value,
            0,
            0,
        )

        self.assertEqual(PositionState.CO_VI_THE, state)
        self.assertEqual(103.0, price)

    async def test_filtered_ma_strategy_returns_sell_on_stop_loss(self):
        bot, _ = self.make_bot()
        bot.client.get_symbol_ticker.return_value = {"price": "98"}
        bot.strategy_name = "filtered_ma"
        bot.strategy = get_strategy("filtered_ma")
        coin_config = SimpleNamespace(coin_symbol="BTCUSDT", interval_type="15m", max_profit=0)
        df = pd.DataFrame(
            {
                "open_time": pd.date_range("2025-01-01", periods=3, freq="min"),
                "open": [100.0, 100.0, 100.0],
                "high": [101.0, 101.0, 101.0],
                "low": [99.0, 98.5, 97.5],
                "close": [100.0, 99.0, 98.0],
                "volume": [1000, 1200, 1300],
                "MA7": [101.0, 100.0, 99.0],
                "MA25": [100.0, 100.0, 100.0],
                "EMA21": [102.0, 101.0, 100.0],
                "EMA55": [101.0, 100.5, 100.0],
                "RSI14": [60.0, 50.0, 40.0],
                "ATR14": [1.0, 1.0, 1.0],
                "VOLUME_SMA20": [900.0, 900.0, 900.0],
            }
        )
        bot.get_historical_data = MagicMock(return_value=df)
        bot.prepare_market_data = MagicMock(return_value=df)

        state, price = await bot.analyze_and_signal(
            coin_config,
            PositionState.CO_VI_THE.value,
            100.0,
            5.0,
        )

        self.assertEqual(PositionState.KHONG_VI_THE, state)
        self.assertEqual(98.0, price)


if __name__ == "__main__":
    unittest.main()