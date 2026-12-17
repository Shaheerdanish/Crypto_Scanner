"""Fair Value Gap (FVG) detection. Phase 1: standalone, no bot changes.

Input: a pandas DataFrame with lowercase open/high/low/close columns,
or a list of dicts with those keys. Only completed candles should be passed.
"""
from __future__ import annotations


def _rows(df):
    if hasattr(df, "to_dict"):  # pandas DataFrame
        return df.to_dict("records")
    return list(df)


def find_fvgs(df):
    """Return all 3-candle FVGs, oldest first.

    Bullish FVG: candle1.high < candle3.low  -> gap [candle1.high, candle3.low]
    Bearish FVG: candle1.low  > candle3.high -> gap [candle3.high, candle1.low]
    """
    rows = _rows(df)
    gaps = []
    for i in range(2, len(rows)):
        c1, c3 = rows[i - 2], rows[i]
        if float(c1["high"]) < float(c3["low"]):
            gaps.append({"kind": "bullish", "index": i,
                         "bottom": float(c1["high"]), "top": float(c3["low"])})
        elif float(c1["low"]) > float(c3["high"]):
            gaps.append({"kind": "bearish", "index": i,
                         "bottom": float(c3["high"]), "top": float(c1["low"])})
    return gaps


def latest_unmitigated_bullish_fvg(df, max_age=50):
    """Most recent bullish FVG not fully filled by a later candle.

    Fully filled = a later candle's low traded at/below the gap bottom.
    Returns None if there is no fresh, unfilled bullish gap.
    """
    rows = _rows(df)
    for gap in reversed(find_fvgs(rows)):
        if gap["kind"] != "bullish":
            continue
        if len(rows) - 1 - gap["index"] > max_age:
            return None
        later = rows[gap["index"] + 1:]
        if any(float(r["low"]) <= gap["bottom"] for r in later):
            continue
        return gap
    return None

def inverse_fvg(df):
    """Bearish FVG broken upward becomes support (inverse FVG)."""
    rows=_rows(df); close=float(rows[-1]["close"]) if rows else 0
    return [g for g in find_fvgs(rows) if g["kind"]=="bearish" and close>g["top"]]
def long_fvg_score(df):
    gap=latest_unmitigated_bullish_fvg(df); inv=inverse_fvg(df); score=0; reasons=[]
    if gap: score+=10; reasons.append("unfilled bullish FVG")
    if inv: score+=5; reasons.append("inverse FVG support")
    return score,reasons,{"fvg":gap,"inverse_fvg":inv[-1] if inv else None}
