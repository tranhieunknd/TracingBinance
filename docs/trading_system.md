# Trading System And Strategy Notes

## 1. What I changed

I refactored the bot so the live trading path and the backtest path use the same strategy engine.
This removes the previous mismatch where strategy logic lived only inside `TradingBot.analyze_and_signal()` and could not be validated independently.

Main changes:
- Fixed scheduler/runtime issues and made tests executable with a clean `.venv`.
- Added reusable strategy modules under `binance_coin/strategies/`.
- Added public-data backtest script at `scripts/backtest_strategies.py`.
- Added test bootstrap script at `scripts/run_tests.ps1` and `run_tests.bat`.
- Set the default runtime strategy to `regime_switch` through `EnvConfig.TRADING_STRATEGY_VALUE()`.

## 2. Assessment of the original algorithm

### Existing live trade evidence from local DB

From `trading_bot.db` / `Manager_Trading` on this machine:
- Total trade rows: `14`
- Closed trades: `5`
- Average closed-trade profit: `-0.8505%`
- Sum of closed-trade profit: `-4.2527%`

Conclusion:
- The currently recorded live trading outcome is not good enough to call the original strategy reliable.
- The sample size is still small, so this is not statistically strong, but it is enough to say the strategy needs better regime filtering and validation.

### Historical backtest on Binance public klines

Backtest setup used in this repo:
- Data source: Binance public `/api/v3/klines`
- Interval: `1h`
- Candles: `1000` per symbol
- Symbols: `BTCUSDT`, `ETHUSDT`, `SOLUSDT`, `NEARUSDT`, `RVNUSDT`, `IOSTUSDT`, `UMAUSDT`, `AXLUSDT`
- Fee assumption: `0.2%` round trip

Latest portfolio-level results are in [docs/strategy_report.md](./strategy_report.md).

High-level result:
- `current_ma`: `+5.17%`
- `donchian_breakout`: `+3.10%`
- `regime_switch`: `+6.81%`
- `filtered_ma`: `+0.80%`

Interpretation:
- The original MA crossover is not universally bad. On recent 1h public data it is mildly positive.
- The problem is that it is too regime-blind. It keeps trading when the market structure changes.
- The best improvement in this codebase was not a full replacement, but a regime-aware wrapper around the existing logic.

## 3. Two methods I recommend

### Method A: `regime_switch`

Purpose:
- Best total return in the current backtest set.
- Keeps the original MA logic where it works, but switches to breakout logic in stronger trend/high-volatility regimes.

How it works:
- If trend and volatility are strong, try `donchian_breakout` first.
- If trend is healthy but not explosive, try `filtered_ma`.
- Otherwise, fall back to the original `current_ma`.

Why I recommend it:
- It produced the best portfolio return in the current benchmark.
- It preserves behavior that already works on some symbols instead of replacing everything blindly.

### Method B: `donchian_breakout`

Purpose:
- Cleaner trend-following strategy with lower turnover than the raw MA crossover.
- Better suited to strong directional coins and expansion phases.

How it works:
- Buy on 20-bar channel breakout with volume confirmation.
- Exit on 10-bar channel breakdown, ATR stop, or momentum fade.

Why I recommend it:
- It had better drawdown characteristics than `current_ma` in this benchmark.
- It clearly outperformed the legacy method on symbols like `ETHUSDT` and `NEARUSDT` in this sample.

## 4. Full program flow

```mermaid
flowchart TD
    A[main.py] --> B[init_db]
    A --> C[init_scheduler]
    C --> D[scan_coin_job]
    D --> E[ConfigCoinRepo.list_check_active_configs]
    E --> F[TradingBot.process_coin_job]
    F --> G[SellBuyRepo.get_by_symbol_interval_stable]
    F --> H[TradingBot.get_historical_data]
    H --> I[TradingBot.prepare_market_data]
    I --> J[Strategy Engine]
    J --> K{Buy / Sell / Hold}
    K -->|Buy| L[SellBuyRepo.buy]
    K -->|Sell| M[SellBuyRepo.sell]
    K -->|Hold| N[Update current profit only]
    L --> O[Logs + metrics]
    M --> O
    N --> O
```

## 5. Strategy flow used by the new runtime default

```mermaid
flowchart TD
    A[Market candles + ticker] --> B[Indicator enrichment]
    B --> C{Trend above EMA55?}
    C -->|No| D[current_ma]
    C -->|Yes| E{ATR / price >= threshold?}
    E -->|Yes| F[donchian_breakout]
    E -->|No| G[filtered_ma]
    F --> H{Signal generated?}
    G --> I{Signal generated?}
    H -->|Yes| J[Return signal]
    H -->|No| D
    I -->|Yes| J
    I -->|No| D
    D --> J
```

## 6. Backtest flow

```mermaid
flowchart TD
    A[Fetch Binance klines] --> B[Build OHLCV DataFrame]
    B --> C[Enrich indicators]
    C --> D[Iterate candle by candle]
    D --> E[Create StrategyContext]
    E --> F[Call selected strategy]
    F --> G{Position change?}
    G -->|Buy| H[Open virtual position]
    G -->|Sell| I[Close trade and book PnL]
    G -->|Hold| J[Continue]
    H --> D
    I --> D
    J --> D
    D --> K[Aggregate metrics]
    K --> L[Write Markdown + JSON report]
```

## 7. How I produced this result

1. Repaired the environment by creating a fresh `.venv` and installing the project requirements.
2. Fixed the runtime bugs that prevented the scheduler and trading loop from behaving deterministically.
3. Added tests so strategy and scheduler behavior can be re-run safely.
4. Extracted strategy logic into reusable modules.
5. Ran a backtest on public Binance data with the same indicator engine used by the bot.
6. Compared returns, win rate, and drawdown before deciding the runtime default.

## 8. How to run everything

### Run tests

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_tests.ps1
```

Or:

```bat
run_tests.bat
```

### Run a fresh backtest

```powershell
.\.venv\Scripts\python.exe scripts\backtest_strategies.py --interval 1h --limit 1000
```

## 9. Practical recommendation

Use `regime_switch` as the default live strategy for now.
Use `donchian_breakout` if you want a simpler pure trend-following mode.
Keep `current_ma` only as a baseline/reference, not as the only production idea.

Before risking larger capital:
- add slippage modeling,
- backtest on the exact coin list you trade live,
- exclude stablecoin-like pairs such as `FDUSDUSDT`,
- and validate separately for `5m`, `15m`, and `1h` because behavior changes materially across intervals.