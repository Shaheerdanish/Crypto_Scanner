import pandas as pd

from features.indicators import wilder_rsi, add_features
from strategy.risk_old_backup import position_size, liquidation_warning


def test_rsi_bounds():
    close = pd.Series([float(i) for i in range(1, 60)])
    rsi = wilder_rsi(close)
    assert rsi.dropna().between(0, 100).all()


def test_position_size_cap():
    result = position_size(equity=100, entry=10, stop_loss=9.9, risk_pct=0.005, max_leverage=3)
    assert result["leverage"] <= 3.0


def test_liquidation_warning():
    warning = liquidation_warning(entry=0.183, stop_loss=0.14, leverage=10)
    assert "WARNING" in warning


def test_no_lookahead_breakout():
    df = pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=30, freq="15min", tz="UTC"),
        "open": [10.0] * 30,
        "high": [11.0] * 29 + [20.0],
        "low": [9.0] * 30,
        "close": [10.0] * 29 + [19.0],
        "volume": [100.0] * 30,
        "funding_rate": [0.0] * 30,
        "open_interest": [1000.0] * 30,
        "liquidations_1h": [0.0] * 30,
    })
    featured = add_features(df)
    assert featured.iloc[-1]["breakout_high"] == 11.0