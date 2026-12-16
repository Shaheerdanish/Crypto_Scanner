import asyncio
import os

from telegram import Bot

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, WATCHLIST, TIMEFRAME, MIN_SCORE
from data.exchange import fetch_market_df
from features.indicators import add_features
from strategy.signals import build_signal
from chart.plot_chart import plot_signal_chart
from bot.telegram_bot import format_signal


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing")

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    os.makedirs("charts", exist_ok=True)

    for symbol in WATCHLIST:
        # One bad symbol must not kill the whole scan.
        try:
            df = fetch_market_df(symbol=symbol, timeframe=TIMEFRAME, limit=300)
            df = add_features(df)
            signal = build_signal(df, symbol=symbol, min_score=MIN_SCORE)

            if signal["side"] == "NO_TRADE":
                print(symbol, "NO_TRADE", signal["score"])
                continue

            chart_path = plot_signal_chart(
                df,
                signal,
                output_path=f"charts/{symbol.replace('/', '_')}.png",
            )
            with open(chart_path, "rb") as photo:
                await bot.send_photo(
                    chat_id=TELEGRAM_CHAT_ID,
                    photo=photo,
                    caption=format_signal(signal),
                )
            print(symbol, signal["side"], signal["score"], "sent")
        except Exception as e:
            print(symbol, "ERROR (skipped):", e)
            continue


if __name__ == "__main__":
    asyncio.run(main())
