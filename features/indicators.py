import numpy as np
import pandas as pd


def ema(series: pd.Series, span: int) -> pd.Series:
    """Exponential moving average. Uses only current and past data."""
    return series.ewm(span=span, adjust=False, min_periods=span).mean()


def wilder_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder RSI. Returns NaN during warm-up period."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    rsi = rsi.where(avg_loss != 0, 100.0)
    rsi = rsi.where(avg_gain != 0, 0.0)
    return rsi


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Wilder Average True Range."""
    prev_close = df["close"].shift(1)
    true_range = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    return true_range.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def zscore(series: pd.Series, window: int = 96) -> pd.Series:
    """Rolling z-score for funding rate crowding."""
    mean = series.rolling(window, min_periods=window).mean()
    std = series.rolling(window, min_periods=window).std(ddof=0)
    return (series - mean) / std.replace(0, np.nan)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Input columns required:
    timestamp, open, high, low, close, volume, funding_rate, open_interest, liquidations_1h

    No lookahead:
    breakout_high and base_low use shift(1), so current bar cannot break itself.
    """
    out = df.copy()

    out["ema9"] = ema(out["close"], 9)
    out["ema50"] = ema(out["close"], 50)
    out["rsi14"] = wilder_rsi(out["close"], 14)
    out["atr14"] = atr(out, 14)
    out["atr_pct"] = out["atr14"] / out["close"].replace(0, np.nan)

    out["vol_ma20"] = out["volume"].rolling(20, min_periods=20).mean()
    out["vol_spike"] = out["volume"] / out["vol_ma20"].replace(0, np.nan)

    out["funding_z"] = zscore(out["funding_rate"], 96)
    out["oi_chg_1h"] = (
        out["open_interest"] / out["open_interest"].shift(4).replace(0, np.nan) - 1
    )
    out["liq_to_oi"] = out["liquidations_1h"] / out["open_interest"].replace(0, np.nan)

    out["breakout_high"] = out["high"].rolling(20, min_periods=20).max().shift(1)
    out["base_low"] = out["low"].rolling(20, min_periods=20).min().shift(1)

    return out