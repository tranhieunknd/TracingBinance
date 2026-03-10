import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from binance_coin.enums.position_state import PositionState
from binance_coin.services.trading_bot import TradingBot


class TradingBotProcessJobTests(unittest.IsolatedAsyncioTestCase):
    async def test_process_coin_job_passes_coin_config_into_analyze_and_signal(self):
        bot = TradingBot(client=MagicMock(), logger=MagicMock())
        coin_config = SimpleNamespace(
            coin_symbol="ETHUSDT",
            interval_type="5m",
            last_checked_time=None,
            max_profit=0,
        )
        bot.analyze_and_signal = AsyncMock(
            return_value=(PositionState.CO_VI_THE, 12.5)
        )
        bot.process_signal = AsyncMock()

        with patch(
            "binance_coin.services.trading_bot.SellBuyRepo.get_by_symbol_interval_stable",
            new=AsyncMock(return_value=None),
        ), patch(
            "binance_coin.services.trading_bot.SellBuyRepo.update_current_profit",
            new=AsyncMock(),
        ):
            await bot.process_coin_job(coin_config)

        bot.analyze_and_signal.assert_awaited_once_with(
            coin_config,
            PositionState.KHONG_VI_THE.value,
            0,
            0,
        )
        bot.process_signal.assert_awaited_once_with(
            "ETHUSDT", "5m", PositionState.CO_VI_THE, 12.5
        )


if __name__ == "__main__":
    unittest.main()