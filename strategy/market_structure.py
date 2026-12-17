"""Market structure: BOS/CHoCH, HH/HL/LH/LL, displacement. No lookahead."""
from strategy.liquidity import swing_highs, swing_lows
def _rows(df): return df.to_dict("records") if hasattr(df,"to_dict") else list(df)
def structure(df):
    rows=_rows(df); sh=swing_highs(rows); sl=swing_lows(rows)
    trend="sideways"
    if len(sh)>=2 and len(sl)>=2:
        if sh[-1]["price"]>sh[-2]["price"] and sl[-1]["price"]>sl[-2]["price"]: trend="up"
        elif sh[-1]["price"]<sh[-2]["price"] and sl[-1]["price"]<sl[-2]["price"]: trend="down"
    close=float(rows[-1]["close"]) if rows else 0
    bos_up=bool(sh and close>sh[-1]["price"]); bos_down=bool(sl and close<sl[-1]["price"])
    # displacement: last body >1.5x avg body of prior 10
    disp=False
    if len(rows)>=11:
        bodies=[abs(float(r["close"])-float(r["open"])) for r in rows[-11:-1]]
        disp=abs(float(rows[-1]["close"])-float(rows[-1]["open"]))>1.5*(sum(bodies)/len(bodies) or 1e-12)
    return {"trend":trend,"bos_up":bos_up,"bos_down":bos_down,"choch_up":trend=="down" and bos_up,"choch_down":trend=="up" and bos_down,"displacement":disp,"last_swing_high":sh[-1]["price"] if sh else None,"last_swing_low":sl[-1]["price"] if sl else None}
def long_structure_score(df):
    s=structure(df); score=0; reasons=[]
    if s["trend"]=="up": score+=10; reasons.append("HH/HL uptrend")
    if s["bos_up"]: score+=10; reasons.append("BOS up")
    if s["choch_up"]: score+=6; reasons.append("CHoCH up")
    if s["displacement"]: score+=5; reasons.append("displacement candle")
    if s["trend"]=="down" and not s["choch_up"]: score-=15; reasons.append("against downtrend")
    return score,reasons,s
