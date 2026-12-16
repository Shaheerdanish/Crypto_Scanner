import os
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_signal_chart(df: pd.DataFrame, signal: dict, output_path: str = "charts/signal.png") -> str:
    """
    Create chart image for Telegram.
    df must contain: timestamp, open, high, low, close, ema9, ema50
    signal must contain: symbol, side, score, entry, stop_loss, tp1, tp2
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    data = df.tail(100).copy()
    x = range(len(data))

    fig, ax = plt.subplots(figsize=(12, 7))

    for i, (_, row) in enumerate(data.iterrows()):
        color = "green" if row["close"] >= row["open"] else "red"
        ax.plot([i, i], [row["low"], row["high"]], color=color, linewidth=1)
        ax.plot([i, i], [row["open"], row["close"]], color=color, linewidth=4)

    ax.plot(x, data["ema9"], label="EMA9", linewidth=1.5)
    ax.plot(x, data["ema50"], label="EMA50", linewidth=1.5)

    if signal["side"] in ("LONG", "SHORT"):
        ax.axhline(signal["entry"], color="blue", linestyle="--", label=f"Entry {signal['entry']:.6f}")
        ax.axhline(signal["stop_loss"], color="red", linestyle="--", label=f"SL {signal['stop_loss']:.6f}")
        ax.axhline(signal["tp1"], color="green", linestyle="--", label=f"TP1 {signal['tp1']:.6f}")
        ax.axhline(signal["tp2"], color="darkgreen", linestyle=":", label=f"TP2 {signal['tp2']:.6f}")

    ax.set_title(f"{signal['symbol']} 15m | {signal['side']} | Score {signal['score']}/100")
    ax.set_xlabel("Last 100 closed candles")
    ax.set_ylabel("Price USDT")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="best")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    return output_path