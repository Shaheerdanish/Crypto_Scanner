import pandas as pd


def score_long(row: pd.Series) -> tuple[int, list[str]]:
    """Score long setup 0-100. Higher is better."""
    score = 0
    reasons = []

    if row["close"] > row["breakout_high"]:
        score += 20
        reasons.append("breakout above 20-bar high")

    if row["vol_spike"] >= 2.0:
        score += 20
        reasons.append(f"volume spike {row['vol_spike']:.2f}x")

    if row["ema9"] > row["ema50"]:
        score += 15
        reasons.append("EMA9 above EMA50")

    if 55 <= row["rsi14"] <= 72:
        score += 15
        reasons.append(f"RSI healthy {row['rsi14']:.1f}")

    if row["oi_chg_1h"] > 0.03:
        score += 15
        reasons.append(f"OI rising {row['oi_chg_1h'] * 100:.1f}% in 1h")

    if pd.isna(row["funding_z"]) or row["funding_z"] < 0.5:
        score += 15
        reasons.append("funding not crowded long")

    return score, reasons


def score_short(row: pd.Series) -> tuple[int, list[str]]:
    """Score short setup 0-100. Higher is better."""
    score = 0
    reasons = []

    if row["close"] < row["base_low"]:
        score += 20
        reasons.append("breakdown below 20-bar low")

    if row["vol_spike"] >= 2.0:
        score += 20
        reasons.append(f"volume spike {row['vol_spike']:.2f}x")

    if row["ema9"] < row["ema50"]:
        score += 15
        reasons.append("EMA9 below EMA50")

    if 28 <= row["rsi14"] <= 45:
        score += 15
        reasons.append(f"RSI weak {row['rsi14']:.1f}")

    if row["oi_chg_1h"] > 0.03:
        score += 15
        reasons.append(f"OI rising {row['oi_chg_1h'] * 100:.1f}% in 1h")

    if pd.isna(row["funding_z"]) or row["funding_z"] > -0.5:
        score += 15
        reasons.append("funding not crowded short")

    return score, reasons


def build_signal(df: pd.DataFrame, symbol: str, min_score: int = 75) -> dict:
    """
    Build signal from last closed candle.
    df must already contain features from add_features().
    """
    row = df.iloc[-1]

    long_score, long_reasons = score_long(row)
    short_score, short_reasons = score_short(row)

    entry = float(row["close"])
    atr_value = float(row["atr14"])

    if long_score >= min_score and long_score >= short_score:
        stop_loss = entry - 1.5 * atr_value
        risk = entry - stop_loss
        return {
            "symbol": symbol,
            "side": "LONG",
            "score": long_score,
            "entry": entry,
            "stop_loss": stop_loss,
            "tp1": entry + 2 * risk,
            "tp2": entry + 4 * risk,
            "reasons": long_reasons,
            "invalidation": "15m close back below breakout level",
        }

    if short_score >= min_score and short_score > long_score:
        stop_loss = entry + 1.5 * atr_value
        risk = stop_loss - entry
        return {
            "symbol": symbol,
            "side": "SHORT",
            "score": short_score,
            "entry": entry,
            "stop_loss": stop_loss,
            "tp1": entry - 2 * risk,
            "tp2": entry - 4 * risk,
            "reasons": short_reasons,
            "invalidation": "15m close back above breakdown level",
        }

    return {
        "symbol": symbol,
        "side": "NO_TRADE",
        "score": max(long_score, short_score),
        "entry": entry,
        "stop_loss": None,
        "tp1": None,
        "tp2": None,
        "reasons": long_reasons if long_score >= short_score else short_reasons,
        "invalidation": "Score below threshold",
    }