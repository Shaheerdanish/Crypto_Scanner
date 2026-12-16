Fix before first GitHub Actions run: Binance 451 on US runners
Problem: your data/exchange.py uses Binance USD-M. On your PC (Pakistan) it
works. GitHub Actions runners are in the US, and Binance blocks US IPs with
HTTP 451 "Service unavailable from a restricted location". So the first
workflow run would fail on BTC/USDT and, with no per-symbol error handling,
the whole scan would crash — it would look like a secrets problem, but it is not.
Fix (2 separate files, replace yours, same names/places):
data/exchange.py — tries Binance first, falls back to OKX public data
   (EDEN-USDT-SWAP is listed on OKX; BTC/ETH too). No API key needed.
scan_once.py — wraps each symbol in try/except so one failing symbol is
   logged and skipped instead of killing the scan; also creates charts/.
Apply:
# copy the 2 files over yours, then:
git add data/exchange.py scan_once.py
git commit -m "Add OKX fallback for Binance 451 on GitHub runners"
git push
Then add the 2 secrets and run the workflow manually.
In the Actions log you should see either normal NO_TRADE lines, or
"Binance failed ... trying OKX fallback" followed by NO_TRADE lines.
Either is success. NO_TRADE for all coins = no Telegram message, that is normal.