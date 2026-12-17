"""Order block, breaker, premium/discount. Long demand only for entries.
Safety fix 2026-12-17: empty/short data returns score 0 "no data" instead of crashing the scan."""
def _rows(df): return df.to_dict("records") if hasattr(df,"to_dict") else list(df)
def latest_bullish_order_block(df,impulse_pct=0.01):
    rows=_rows(df)
    for i in range(len(rows)-2,0,-1):
        c,n=rows[i],rows[i+1]
        if float(c["close"])<float(c["open"]) and float(n["close"])>float(c["high"])*(1+impulse_pct):
            return {"index":i,"bottom":float(c["low"]),"top":float(c["high"]),"mitigated":any(float(r["low"])<=float(c["low"]) for r in rows[i+2:])}
    return None
def premium_discount(df,lookback=100):
    rows=_rows(df)[-lookback:]
    if not rows: return None
    hi=max(float(r["high"]) for r in rows); lo=min(float(r["low"]) for r in rows); close=float(rows[-1]["close"]); eq=(hi+lo)/2
    return {"high":hi,"low":lo,"equilibrium":eq,"zone":"discount" if close<eq else "premium","position_pct":round((close-lo)/(hi-lo)*100,1) if hi>lo else 50}
def long_ob_score(df):
    rows=_rows(df)
    if len(rows)<3: return 0,["order block: no data"],{"order_block":None,"premium_discount":None}
    ob=latest_bullish_order_block(rows); pd=premium_discount(rows); score=0; reasons=[]
    if ob and not ob["mitigated"]: score+=8; reasons.append("unmitigated bullish OB")
    if pd and pd["zone"]=="discount": score+=6; reasons.append("discount zone")
    elif pd: score-=6; reasons.append("premium zone, poor RR")
    return score,reasons,{"order_block":ob,"premium_discount":pd}