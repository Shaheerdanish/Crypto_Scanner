"""Multi-timeframe + BTC filter + session. Input dict timeframe->df.
Safety fix 2026-12-17: no data = score 0. Old version gave +3 session points with zero data (free points)."""
from strategy.market_structure import structure
from datetime import datetime,timezone
def mtf_long_score(frames,btc_frames=None):
    frames=frames or {}
    if not frames and not btc_frames: return 0,["multi-timeframe: no data"],{}
    score=0; reasons=[]; details={}
    weights={"4h":12,"1h":10,"15m":8}
    for tf,w in weights.items():
        if tf in frames:
            s=structure(frames[tf]); details[tf]=s
            if s["trend"]=="up" or s["bos_up"]: score+=w; reasons.append(tf+" bullish")
            elif s["trend"]=="down": score-=w; reasons.append(tf+" bearish")
    if btc_frames and "4h" in btc_frames:
        b=structure(btc_frames["4h"]); details["btc_4h"]=b
        if b["trend"]=="down" and not b["choch_up"]: score-=15; reasons.append("BTC 4h down, block alt longs")
        elif b["trend"]=="up": score+=6; reasons.append("BTC 4h up")
    if frames:
        hour=datetime.now(timezone.utc).hour
        session="London/NY overlap" if 13<=hour<17 else "London" if 8<=hour<13 else "New York" if 17<=hour<21 else "Asia/low liquidity"
        if session=="Asia/low liquidity": score-=4; reasons.append(session)
        else: score+=3; reasons.append(session+" session")
    return score,reasons,details
