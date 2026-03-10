import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from binance_coin.jobs import scan_coin_job


class ScanCoinJobTests(unittest.IsolatedAsyncioTestCase):
    async def test_scan_coin_job_processes_all_due_configs(self):
        coins = [
            SimpleNamespace(coin_symbol="BTCUSDT", interval_type="5m"),
            SimpleNamespace(coin_symbol="ETHUSDT", interval_type="15m"),
        ]
        bot = SimpleNamespace(process_coin_job=AsyncMock(return_value=None))

        with patch(
            "binance_coin.jobs.scan_coin_job.ConfigCoinRepo.list_check_active_configs",
            new=AsyncMock(return_value=coins),
        ), patch(
            "binance_coin.jobs.scan_coin_job.get_trading_bot",
            return_value=bot,
        ):
            results = await scan_coin_job.scan_coin_job()

        self.assertEqual([None, None], results)
        self.assertEqual(2, bot.process_coin_job.await_count)


if __name__ == "__main__":
    unittest.main()