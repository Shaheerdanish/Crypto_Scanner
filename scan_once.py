import os, asyncio
from typing import cast
import pandas as pd
from telegram import Bot
from config import WATCHLIST, MIN_SCORE
from data.exchange import fetch_market_df
from data.coinfuty import fetch_coinfuty_markets, get_float
from features.indicators import add_features
from strategy.signals import build_signal

CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "8194967671")
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def send(text):
    if TOKEN:
        await Bot(TOKEN).send_message(chat_id=CHAT_ID, text=text)

def coinfuty_bonus(symbol, markets):
    base = symbol.split("/")[0].upper()
    row = markets.get(base, {})
    if not row:
        return 0, "Coinfuty: no data"
    oi = get_float(row, ["oi_change_24h", "open_interest_change_24h", "oi24h", "oi_24h_change"])
    funding = get_float(row, ["funding", "funding_rate", "funding_apr"])
    ls = get_float(row, ["long_short_ratio", "longShortRatio", "ls_ratio"], 1.0)
    vol = get_float(row, ["volume_change_24h", "volume_24h_change", "vol24h_change"])
    ch24 = get_float(row, ["price_change_24h", "change_24h", "price24h"])
    score = 0
    if oi > 0: score += 5
    if funding <= 0.01: score += 5
    if ls < 1.0: score += 5
    if vol > 0: score += 5
    if 2 <= ch24 <= 15: score += 5
    return score, f"Coinfuty OI24h {oi:.2f}% | Funding {funding} | L/S {ls} | VolCh {vol:.2f}% | 24h {ch24:.2f}%"

async def main():
    markets = fetch_coinfuty_markets()
    alerts = []
    errors = 0
    for symbol in WATCHLIST:
        try:
            df = add_features(fetch_market_df(symbol))
            sig = build_signal(df, symbol)
            bonus, line = coinfuty_bonus(symbol, markets)
            total = sig.get("score", 0) + bonus
            print(symbol, sig.get("side"), "score", total, line)
            if sig.get("side") == "LONG" and total >= max(MIN_SCORE, 80):
                entry = sig["entry"]; sl = sig["stop_loss"]
                tp1 = entry * 1.10; tp2 = entry * 1.25
                alerts.append(
                    f"LONG WATCH — {symbol} Score {total}/100\n"
                    f"Entry zone: {entry:.6g} (only on retest hold)\n"
                    f"Stop loss: {sl:.6g}\n"
                    f"TP1: {tp1:.6g} (+10%)\n"
                    f"TP2 stretch: {tp2:.6g} (+25% only if momentum continues)\n"
                    f"{line}\n"
                    f"Invalidation: 15m close below stop loss\n"
                    f"Risk: 0.5% equity, max 3x. Paper research only, not financial advice."
                )
        except Exception as e:
            errors += 1
            print("ERROR", symbol, e)
    for a in alerts[:1]:
        await send(a)
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
        await send(f"Coinfuty scanner test done. Alerts: {len(alerts)} Errors: {errors} Coins: {len(WATCHLIST)}")

if __name__ == "__main__":
    asyncio.run(main())
