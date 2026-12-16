import csv
import os
from datetime import datetime, timezone


JOURNAL_PATH = "journal/trades.csv"
FIELDS = [
    "time_utc", "symbol", "side", "score", "entry",
    "stop_loss", "tp1", "tp2", "status", "exit_price", "result_r",
]


def log_signal(signal: dict) -> None:
    """Save LONG/SHORT paper signal to CSV journal."""
    if signal["side"] == "NO_TRADE":
        return

    os.makedirs("journal", exist_ok=True)
    file_exists = os.path.exists(JOURNAL_PATH)

    with open(JOURNAL_PATH, "a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "time_utc": datetime.now(timezone.utc).isoformat(),
            "symbol": signal["symbol"],
            "side": signal["side"],
            "score": signal["score"],
            "entry": signal["entry"],
            "stop_loss": signal["stop_loss"],
            "tp1": signal["tp1"],
            "tp2": signal["tp2"],
            "status": "OPEN",
            "exit_price": "",
            "result_r": "",
        })


def check_position(signal: dict, current_price: float) -> str:
    """Check if TP or SL hit for paper position."""
    if signal["side"] == "LONG":
        if current_price <= signal["stop_loss"]:
            return "STOP_LOSS_HIT"
        if current_price >= signal["tp2"]:
            return "TP2_HIT"
        if current_price >= signal["tp1"]:
            return "TP1_HIT"

    if signal["side"] == "SHORT":
        if current_price >= signal["stop_loss"]:
            return "STOP_LOSS_HIT"
        if current_price <= signal["tp2"]:
            return "TP2_HIT"
        if current_price <= signal["tp1"]:
            return "TP1_HIT"

    return "OPEN"