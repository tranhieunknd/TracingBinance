import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd

from binance_coin.enums.position_state import PositionState
from binance_coin.services.trading_bot import TradingBot


class TradingBotSignalTests(unittest.IsolatedAsyncioTestCase):
    def make_bot(self):
        client = MagicMock()
        client.get_symbol_ticker.return_value = {"price": "103"}
        logger = MagicMock()
        return TradingBot(client=client, logger=logger), client

    async def test_analyze_and_signal_returns_buy_on_ma_crossover(self):
        bot, _ = self.make_bot()
        coin_config = SimpleNamespace(coin_symbol="BTCUSDT", interval_type="15m", max_profit=0)
        df = pd.DataFrame(
            {
                "open_time": pd.date_range("2025-01-01", periods=3, freq="min"),
                "close": [100.0, 101.0, 102.0],
                bot.MA_LINE_1_NAME: [98.0, 99.0, 101.0],
                bot.MA_LINE_2_NAME: [100.0, 100.0, 100.0],
            }
        )
        bot.get_historical_data = MagicMock(return_value=df)
        bot.calculate_moving_averages = MagicMock(return_value=df)

        state, price = await bot.analyze_and_signal(
            coin_config,
            PositionState.KHONG_VI_THE.value,
            0,
            0,
        )

        self.assertEqual(PositionState.CO_VI_THE, state)
        self.assertEqual(103.0, price)

    async def test_analyze_and_signal_returns_sell_on_stop_loss(self):
        bot, _ = self.make_bot()
        bot.client.get_symbol_ticker.return_value = {"price": "98"}
        coin_config = SimpleNamespace(coin_symbol="BTCUSDT", interval_type="15m", max_profit=0)
        df = pd.DataFrame(
            {
                "open_time": pd.date_range("2025-01-01", periods=3, freq="min"),
                "close": [100.0, 101.0, 102.0],
                bot.MA_LINE_1_NAME: [101.0, 102.0, 103.0],
                bot.MA_LINE_2_NAME: [100.0, 100.0, 100.0],
            }
        )
        bot.get_historical_data = MagicMock(return_value=df)
        bot.calculate_moving_averages = MagicMock(return_value=df)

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