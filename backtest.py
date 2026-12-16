import pandas as pd

from features.indicators import add_features
from strategy.signals import build_signal


def run_backtest(df: pd.DataFrame, symbol: str = "BTC/USDT", fee_pct: float = 0.0005, slippage_pct: float = 0.0005) -> dict:
    """
    Simple event backtest.
    Signal at bar t, entry at bar t+1 open. No lookahead.
    Exit at TP1, SL, or after 16 bars time stop.
    """
    data = add_features(df)
    trades = []
    i = 60

    while i < len(data) - 17:
        window = data.iloc[: i + 1]
        signal = build_signal(window, symbol=symbol, min_score=75)

        if signal["side"] == "NO_TRADE":
            i += 1
            continue

        entry_bar = data.iloc[i + 1]
        entry = float(entry_bar["open"]) * (1 + slippage_pct if signal["side"] == "LONG" else 1 - slippage_pct)
        stop_loss = signal["stop_loss"]
        tp1 = signal["tp1"]
        exit_price = float(data.iloc[i + 16]["close"])
        result = "TIME_STOP"

        for j in range(i + 1, i + 17):
            bar = data.iloc[j]
            if signal["side"] == "LONG":
                if bar["low"] <= stop_loss:
                    exit_price = stop_loss
                    result = "STOP_LOSS"
                    break
                if bar["high"] >= tp1:
                    exit_price = tp1
                    result = "TP1"
                    break
            else:
                if bar["high"] >= stop_loss:
                    exit_price = stop_loss
                    result = "STOP_LOSS"
                    break
                if bar["low"] <= tp1:
                    exit_price = tp1
                    result = "TP1"
                    break

        if signal["side"] == "LONG":
            pnl_pct = (exit_price - entry) / entry - 2 * fee_pct
        else:
            pnl_pct = (entry - exit_price) / entry - 2 * fee_pct

        trades.append({
            "symbol": symbol,
            "side": signal["side"],
            "entry": entry,
            "exit": exit_price,
            "result": result,
            "pnl_pct": pnl_pct,
        })

        i += 17

    if not trades:
        return {"trades": 0, "win_rate": 0.0, "total_pnl_pct": 0.0, "profit_factor": 0.0}

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] <= 0]
    gross_profit = sum(t["pnl_pct"] for t in wins)
    gross_loss = abs(sum(t["pnl_pct"] for t in losses))

    return {
        "trades": len(trades),
        "win_rate": len(wins) / len(trades) * 100,
        "total_pnl_pct": sum(t["pnl_pct"] for t in trades) * 100,
        "profit_factor": gross_profit / gross_loss if gross_loss else 0.0,
    }