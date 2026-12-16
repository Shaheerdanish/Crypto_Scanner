import asyncio
import os
from journal.paper_journal import log_signal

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
    summary_lines = [f"Crypto Scanner {TIMEFRAME} summary"]

    for symbol in WATCHLIST:
        try:
            df = fetch_market_df(symbol=symbol, timeframe=TIMEFRAME, limit=300)
            df = add_features(df)
            signal = build_signal(df, symbol=symbol, min_score=MIN_SCORE)
            log_signal(signal)

            summary_lines.append(
                f"{symbol}: {signal['side']} | Score {signal['score']}/100 | Price {signal['entry']:.6f}"
            )
            print(symbol, signal["side"], signal["score"])

            if signal["side"] != "NO_TRADE":
                os.makedirs("charts", exist_ok=True)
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

        except Exception as error:
            summary_lines.append(f"{symbol}: ERROR {error}")
            print(symbol, "ERROR", error)

    summary_lines.append("Paper research only. Not financial advice.")
    await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text="\n".join(summary_lines))
    print("Summary sent to Telegram")


if __name__ == "__main__":
    asyncio.run(main())