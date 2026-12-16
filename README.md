Crypto Pump Scanner
A paper-trading research scanner that scores 15-minute crypto candles for the
pattern that often appears before a large move: a quiet base, a volume spike,
a resistance breakout with trend confirmation, and (when real data is supplied)
rising open interest with crowded shorts.
It does not predict a future gainer and places no orders. A signal is a
probability filter for study. Journal 30 paper trades before considering any
real money, risk 0.5% of equity per trade, and never trade borrowed money.
Run it
pip install -r requirements.txt
python src/scanner.py data/sample_15m.csv
python src/scanner.py data/sample_15m.csv --backtest
python -m pytest tests -q
Input CSV columns: timestamp,open,high,low,close,volume.
Optional real derivatives columns: funding_rate,open_interest,liquidations_1h
(then add --require-derivatives). The sample CSV is synthetic practice data,
not live market data.
Rules (no lookahead)
Signal at bar t uses only data up to t; entry is bar t+1 open.
Breakout = close above the highest high of the previous 20 bars.
EMA9 > EMA50, Wilder RSI(14) between 55 and 72, volume >= 2x the prior
  20-bar average.
Stop = entry - 1.5 x ATR(14); target = +2R; time stop = 16 bars.
Backtest charges 0.05% fee + 0.05% slippage on each side.
Circuit breakers: stop for the day at -2% equity, for the week at -5%.
Structure
src/indicators.py - EMA, Wilder RSI/ATR, funding z-score, OI change
src/signals.py - explicit entry rule + 0-100 research score
src/risk.py - position sizing (0.5% risk, 3x leverage cap), circuit breakers
src/backtest.py - next-bar execution backtest with fees and slippage
src/scanner.py - command-line entry point
tests/test_scanner.py - RSI bounds, no-lookahead, sizing, breaker tests
GITHUB_PRACTICE.md - issue -> branch -> commit -> PR -> review -> Actions steps
>>>>>>> 459528c (Add crypto signal scanner bot)
