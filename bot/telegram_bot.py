from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from config import TELEGRAM_BOT_TOKEN, WATCHLIST, TIMEFRAME, MIN_SCORE
from data.exchange import fetch_market_df
from features.indicators import add_features
from strategy.signals import build_signal
from chart.plot_chart import plot_signal_chart


def analyze_symbol(symbol: str) -> tuple[dict, str]:
    """Fetch data, calculate features, build signal, create chart."""
    df = fetch_market_df(symbol=symbol, timeframe=TIMEFRAME, limit=300)
    df = add_features(df)
    signal = build_signal(df, symbol=symbol, min_score=MIN_SCORE)
    chart_path = plot_signal_chart(df, signal, output_path=f"charts/{symbol.replace('/', '_')}.png")
    return signal, chart_path


def format_signal(signal: dict) -> str:
    """Format signal message for Telegram."""
    reasons = "\n".join(f"- {reason}" for reason in signal["reasons"])

    if signal["side"] == "NO_TRADE":
        return (
            f"{signal['symbol']} {TIMEFRAME}\n"
            f"NO TRADE\n"
            f"Score: {signal['score']}/100\n"
            f"Price: {signal['entry']:.6f}\n\n"
            f"Reasons:\n{reasons}\n\n"
            f"Paper research only. Not financial advice."
        )

    return (
        f"{signal['side']} SIGNAL: {signal['symbol']} {TIMEFRAME}\n"
        f"Score: {signal['score']}/100\n"
        f"Entry zone: {signal['entry']:.6f}\n"
        f"Stop Loss: {signal['stop_loss']:.6f}\n"
        f"TP1: {signal['tp1']:.6f}\n"
        f"TP2: {signal['tp2']:.6f}\n"
        f"Risk: 0.5% equity\n"
        f"Invalidation: {signal['invalidation']}\n\n"
        f"Reasons:\n{reasons}\n\n"
        f"Paper trade only. Not financial advice."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    await update.message.reply_text(
        "Crypto Signal Bot ready.\n"
        "Commands:\n"
        "/scan - scan watchlist\n"
        "/signal EDEN - analyze one coin\n"
        "/signal POWER - analyze POWER"
    )


async def signal_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    if not context.args:
        await update.message.reply_text("Use: /signal EDEN")
        return

    coin = context.args[0].upper().replace("/USDT", "")
    symbol = f"{coin}/USDT"

    await update.message.reply_text(f"Analyzing {symbol} {TIMEFRAME}...")

    try:
        signal, chart_path = analyze_symbol(symbol)
        with open(chart_path, "rb") as photo:
            await update.message.reply_photo(photo=photo, caption=format_signal(signal))
    except Exception as error:
        await update.message.reply_text(f"Error analyzing {symbol}: {error}")


async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    await update.message.reply_text("Scanning watchlist...")

    for symbol in WATCHLIST:
        try:
            signal, chart_path = analyze_symbol(symbol)
            if signal["side"] != "NO_TRADE":
                with open(chart_path, "rb") as photo:
                    await update.message.reply_photo(photo=photo, caption=format_signal(signal))
            else:
                await update.message.reply_text(format_signal(signal))
        except Exception as error:
            await update.message.reply_text(f"Error scanning {symbol}: {error}")


def run_bot() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN missing in .env file")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("signal", signal_command))
    app.add_handler(CommandHandler("scan", scan_command))
    app.run_polling()
    app.run_polling(bootstrap_retries=5, timeout=30)