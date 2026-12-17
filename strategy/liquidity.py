"""Liquidity-based TP/SL levels. Phase 1: standalone, no bot changes.

Replaces fixed +10% / +25% targets with real structure:
  TP1 = nearest confirmed swing high above entry (liquidity pool)
  TP2 = next distinct swing high above TP1
  SL  = below the bullish FVG bottom (or last swing low), minus ATR buffer
Trade is rejected when TP1 is closer than 1.5R. No lookahead: a swing needs
`right` candles after it, so the last `right` candles never form a swing.
"""
from __future__ import annotations

from strategy.fvg import latest_unmitigated_bullish_fvg


def _rows(df):
    if hasattr(df, "to_dict"):
        return df.to_dict("records")
    return list(df)


def swing_highs(df, left=2, right=2):
    rows = _rows(df)
    highs = [float(r["high"]) for r in rows]
    out = []
    for i in range(left, len(rows) - right):
        window = highs[i - left:i + right + 1]
        if highs[i] == max(window) and window.count(highs[i]) == 1:
            out.append({"index": i, "price": highs[i]})
    return out


def swing_lows(df, left=2, right=2):
    rows = _rows(df)
    lows = [float(r["low"]) for r in rows]
    out = []
    for i in range(left, len(rows) - right):
        window = lows[i - left:i + right + 1]
        if lows[i] == min(window) and window.count(lows[i]) == 1:
            out.append({"index": i, "price": lows[i]})
    return out


def liquidity_targets(entry, df, min_gap_pct=0.003, cluster_pct=0.0015):
    """TP1/TP2 from swing-high liquidity above entry (long only).

    Targets must sit at least min_gap_pct above entry; near-equal highs
    (within cluster_pct) count as one pool, not two separate TPs.
    """
    entry = float(entry)
    levels = sorted({s["price"] for s in swing_highs(df)
                     if s["price"] > entry * (1 + min_gap_pct)})
    pools = []
    for price in levels:
        if pools and price <= pools[-1] * (1 + cluster_pct):
            continue
        pools.append(price)
    tp1 = pools[0] if pools else None
    tp2 = pools[1] if len(pools) > 1 else None
    return tp1, tp2


def secure_long_levels(entry, df, atr, min_rr=1.5):
    """Full long plan, or a rejection reason. Never invents a target."""
    entry, atr = float(entry), float(atr)
    if entry <= 0 or atr <= 0:
        return {"ok": False, "reason": "bad entry/atr"}

    fvg = latest_unmitigated_bullish_fvg(df)
    lows = [s["price"] for s in swing_lows(df) if s["price"] < entry]
    if fvg and fvg["bottom"] < entry:
        sl_base, sl_source = fvg["bottom"], "bullish FVG bottom"
    elif lows:
        sl_base, sl_source = max(lows), "last swing low"
    else:
        return {"ok": False, "reason": "no FVG or swing low below entry for SL"}
    stop = sl_base - 0.25 * atr
    risk = entry - stop
    if risk <= 0:
        return {"ok": False, "reason": "stop not below entry"}

    tp1, tp2 = liquidity_targets(entry, df)
    if tp1 is None:
        return {"ok": False, "reason": "no liquidity pool above entry"}
    rr1 = (tp1 - entry) / risk
    if rr1 < min_rr:
        return {"ok": False,
                "reason": f"TP1 only {rr1:.2f}R (< {min_rr}R), skip trade",
                "tp1": tp1, "stop": stop}
    return {"ok": True, "entry": entry, "stop": stop, "sl_source": sl_source,
            "tp1": tp1, "tp2": tp2, "rr1": round(rr1, 2),
            "rr2": round((tp2 - entry) / risk, 2) if tp2 else None,
            "fvg": fvg}

def liquidity_sweep(df):
    """Sweep: wick below prior swing low, close back above it = stop hunt."""
    rows=_rows(df); lows=swing_lows(rows)
    if not lows or not rows: return {"sweep_up":False}
    level=lows[-1]["price"]; last=rows[-1]
    return {"sweep_up":float(last["low"])<level<float(last["close"]),"level":level}
def equal_highs(df,tolerance_pct=0.0015):
    levels=sorted(s["price"] for s in swing_highs(df)); out=[]
    for a,b in zip(levels,levels[1:]):
        if b<=a*(1+tolerance_pct): out.append((a+b)/2)
    return out
