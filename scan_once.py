from data.coinfuty import fetch_coinfuty_markets, coinfuty_long_score
import os, asyncio
from telegram import Bot
from config import WATCHLIST, MIN_SCORE
from data.exchange import fetch_market_df
from data.coinfuty import fetch_coinfuty_markets, coinfuty_long_score
from features.indicators import add_features
from strategy.signals import build_signal
from strategy.liquidity import secure_long_levels
from strategy.risk import atr, trade_allowed

CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def send(text):
    if TOKEN and CHAT_ID:
        await Bot(TOKEN).send_message(chat_id=CHAT_ID, text=text)

async def main():
    markets = fetch_coinfuty_markets()
    alerts, errors = [], 0
    for symbol in WATCHLIST:
        try:
            df = add_features(fetch_market_df(symbol))
            sig = build_signal(df, symbol)
            base = symbol.split("/")[0].upper()
            bonus, reasons, cdata = coinfuty_long_score(markets.get(base))
            total = min(100, sig.get("score", 0) + bonus)
            print(symbol, sig.get("side"), "score", total, reasons)
            if sig.get("side") != "LONG" or total < max(MIN_SCORE, 80):
                continue
            if not cdata.get("data"):
                print(symbol, "WATCH only: Coinfuty no data")
                continue
            entry = float(sig["entry"])
            levels = secure_long_levels(entry, df, atr(df))
            if not levels.get("ok"):
                print(symbol, "SKIP levels:", levels.get("reason"))
                continue
            ok, why = trade_allowed(entry, levels["stop"], levels["tp1"], atr(df))
            if not ok:
                print(symbol, "SKIP risk:", why)
                continue
            tp2_line = f"TP2 liquidity: {levels['tp2']:.6g} ({levels['rr2']}R)\n" if levels.get("tp2") else ""
            alerts.append((total,
                f"LONG WATCH — {symbol} Score {total}/100\n"
                f"Entry zone: {entry:.6g} (only on retest hold)\n"
                f"Stop loss: {levels['stop']:.6g} ({levels['sl_source']})\n"
                f"TP1 liquidity: {levels['tp1']:.6g} ({levels['rr1']}R)\n"
                f"{tp2_line}"
                f"Coinfuty: {', '.join(reasons)}\n"
                f"Invalidation: 15m close below stop loss\n"
                f"Risk: 0.5% equity, max 3x. Paper research only, not financial advice."
            ))
        except Exception as e:
            errors += 1
            print("ERROR", symbol, e)
    # Best setups first: never drop a 95 because it was 4th in WATCHLIST order
    for _score, a in sorted(alerts, key=lambda x: x[0], reverse=True)[:3]:
        await send(a)
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
        await send(f"Scanner test done. Alerts: {len(alerts)} Errors: {errors} Coins: {len(WATCHLIST)}")

if __name__ == "__main__":
    asyncio.run(main())
