# Strategy Backtest Report

- Interval: `1h`
- Candles per symbol: `1000`
- Round-trip fee assumption: `0.2%`

## Portfolio Summary

| Strategy | Symbols | Trades | Avg Win Rate | Avg Trade % | Portfolio Return % | Worst Drawdown % |
|---|---:|---:|---:|---:|---:|---:|
| regime_switch | 8 | 145 | 33.38 | 0.42 | 6.81 | 13.07 |
| current_ma | 8 | 140 | 31.62 | 0.33 | 5.17 | 13.29 |
| donchian_breakout | 8 | 102 | 38.52 | 0.32 | 3.10 | 11.42 |
| filtered_ma | 8 | 8 | 31.25 | 0.57 | 0.80 | 4.54 |

## Per Symbol

| Symbol | Strategy | Trades | Win Rate % | Total Return % | Avg Trade % | Max Drawdown % | Ending Capital |
|---|---|---:|---:|---:|---:|---:|---:|
| AXLUSDT | current_ma | 20 | 25.00 | 4.68 | 0.38 | 10.89 | 1046.84 |
| AXLUSDT | donchian_breakout | 13 | 38.46 | -2.59 | -0.08 | 11.42 | 974.09 |
| AXLUSDT | filtered_ma | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 1000.00 |
| AXLUSDT | regime_switch | 22 | 27.27 | -1.09 | 0.10 | 13.07 | 989.06 |
| BTCUSDT | current_ma | 17 | 29.41 | -1.25 | -0.05 | 7.44 | 987.53 |
| BTCUSDT | donchian_breakout | 16 | 37.50 | -1.74 | -0.09 | 6.67 | 982.65 |
| BTCUSDT | filtered_ma | 1 | 100.00 | 1.59 | 1.59 | 0.00 | 1015.88 |
| BTCUSDT | regime_switch | 17 | 35.29 | 4.89 | 0.31 | 4.09 | 1048.90 |
| ETHUSDT | current_ma | 13 | 30.77 | -1.47 | -0.08 | 5.51 | 985.33 |
| ETHUSDT | donchian_breakout | 11 | 45.45 | 10.57 | 0.95 | 3.48 | 1105.74 |
| ETHUSDT | filtered_ma | 1 | 0.00 | -2.08 | -2.08 | 2.08 | 979.22 |
| ETHUSDT | regime_switch | 13 | 30.77 | -1.36 | -0.08 | 4.61 | 986.45 |
| IOSTUSDT | current_ma | 17 | 35.29 | -2.30 | -0.11 | 5.80 | 977.02 |
| IOSTUSDT | donchian_breakout | 11 | 36.36 | -0.98 | -0.07 | 3.98 | 990.23 |
| IOSTUSDT | filtered_ma | 1 | 100.00 | 4.61 | 4.61 | 0.00 | 1046.08 |
| IOSTUSDT | regime_switch | 17 | 35.29 | 3.40 | 0.22 | 5.80 | 1034.01 |
| NEARUSDT | current_ma | 20 | 25.00 | -10.48 | -0.53 | 13.29 | 895.20 |
| NEARUSDT | donchian_breakout | 11 | 45.45 | 19.84 | 1.84 | 4.92 | 1198.44 |
| NEARUSDT | filtered_ma | 2 | 50.00 | 8.36 | 4.32 | 2.54 | 1083.58 |
| NEARUSDT | regime_switch | 22 | 27.27 | -8.17 | -0.36 | 12.23 | 918.29 |
| RVNUSDT | current_ma | 18 | 44.44 | 13.86 | 0.80 | 7.01 | 1138.63 |
| RVNUSDT | donchian_breakout | 13 | 38.46 | -2.17 | -0.15 | 4.61 | 978.25 |
| RVNUSDT | filtered_ma | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 1000.00 |
| RVNUSDT | regime_switch | 18 | 50.00 | 18.63 | 1.02 | 7.01 | 1186.32 |
| SOLUSDT | current_ma | 17 | 35.29 | 14.68 | 0.89 | 5.93 | 1146.85 |
| SOLUSDT | donchian_breakout | 14 | 35.71 | 4.90 | 0.39 | 5.98 | 1049.03 |
| SOLUSDT | filtered_ma | 2 | 0.00 | -4.54 | -2.30 | 4.54 | 954.59 |
| SOLUSDT | regime_switch | 18 | 33.33 | 13.38 | 0.78 | 6.56 | 1133.82 |
| UMAUSDT | current_ma | 18 | 27.78 | 23.63 | 1.35 | 10.03 | 1236.29 |
| UMAUSDT | donchian_breakout | 13 | 30.77 | -3.03 | -0.19 | 10.01 | 969.73 |
| UMAUSDT | filtered_ma | 1 | 0.00 | -1.55 | -1.55 | 1.55 | 984.46 |
| UMAUSDT | regime_switch | 18 | 27.78 | 24.77 | 1.40 | 9.40 | 1247.66 |