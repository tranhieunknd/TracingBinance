import numpy as np
import pandas as pd

from . import current_ma, donchian_breakout, filtered_ma, regime_switch


STRATEGIES = {
    "current_ma": current_ma.evaluate,
    "filtered_ma": filtered_ma.evaluate,
    "donchian_breakout": donchian_breakout.evaluate,
    "regime_switch": regime_switch.evaluate,
}


def list_strategy_names() -> list[str]:
    return sorted(STRATEGIES.keys())


def get_strategy(name: str):
    strategy_name = (name or "regime_switch").strip().lower()
    if strategy_name not in STRATEGIES:
        raise ValueError(
            f"Unknown strategy '{strategy_name}'. Available: {', '.join(list_strategy_names())}"
        )
    return STRATEGIES[strategy_name]


def enrich_market_data(df: pd.DataFrame) -> pd.DataFrame:
    enriched = df.copy()
    close = enriched["close"]
    high = enriched["high"]
    low = enriched["low"]

    enriched["MA7"] = close.rolling(window=7).mean()
    enriched["MA25"] = close.rolling(window=25).mean()
    enriched["EMA21"] = close.ewm(span=21, adjust=False).mean()
    enriched["EMA55"] = close.ewm(span=55, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean().replace(0, np.nan)
    rs = avg_gain / avg_loss
    enriched["RSI14"] = (100.0 - (100.0 / (1.0 + rs))).astype(float)
    enriched["RSI14"] = enriched["RSI14"].fillna(50.0)

    prev_close = close.shift(1)
    true_range = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    enriched["ATR14"] = true_range.rolling(window=14).mean()

    enriched["DONCHIAN_HIGH_20"] = high.rolling(window=20).max().shift(1)
    enriched["DONCHIAN_LOW_10"] = low.rolling(window=10).min().shift(1)
    enriched["VOLUME_SMA20"] = enriched["volume"].rolling(window=20).mean()

    enriched.dropna(inplace=True)
    enriched.reset_index(drop=True, inplace=True)
    return enriched