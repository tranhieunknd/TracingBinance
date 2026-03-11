import unittest

import pandas as pd

from binance_coin.strategies.registry import enrich_market_data, list_strategy_names


class StrategyRegistryTests(unittest.TestCase):
    def test_enrich_market_data_adds_required_columns(self):
        rows = 80
        df = pd.DataFrame(
            {
                "open_time": pd.date_range("2025-01-01", periods=rows, freq="h"),
                "open": [100 + i * 0.1 for i in range(rows)],
                "high": [101 + i * 0.1 for i in range(rows)],
                "low": [99 + i * 0.1 for i in range(rows)],
                "close": [100 + i * 0.1 for i in range(rows)],
                "volume": [1000 + i for i in range(rows)],
            }
        )

        enriched = enrich_market_data(df)

        for column in [
            "MA7",
            "MA25",
            "EMA21",
            "EMA55",
            "RSI14",
            "ATR14",
            "DONCHIAN_HIGH_20",
            "DONCHIAN_LOW_10",
            "VOLUME_SMA20",
        ]:
            self.assertIn(column, enriched.columns)

    def test_expected_strategies_are_registered(self):
        self.assertEqual(
            ["current_ma", "donchian_breakout", "filtered_ma", "regime_switch"],
            list_strategy_names(),
        )


if __name__ == "__main__":
    unittest.main()