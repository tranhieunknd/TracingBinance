import unittest
from datetime import datetime, timedelta, timezone

from binance_coin.repo.config_coin_repo import ConfigCoinRepo


class ConfigCoinRepoWindowTests(unittest.TestCase):
    def test_active_window_allows_open_ended_range(self):
        now = datetime.now(timezone.utc)
        self.assertTrue(ConfigCoinRepo.is_active_window(None, None, now))

    def test_active_window_rejects_future_start(self):
        now = datetime.now(timezone.utc)
        self.assertFalse(
            ConfigCoinRepo.is_active_window(now + timedelta(minutes=1), None, now)
        )

    def test_active_window_rejects_expired_end(self):
        now = datetime.now(timezone.utc)
        self.assertFalse(
            ConfigCoinRepo.is_active_window(None, now - timedelta(seconds=1), now)
        )


if __name__ == "__main__":
    unittest.main()