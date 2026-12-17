"""Volume profile POC/value area, VWAP, climax/absorption. Stdlib only.
Safety fix 2026-12-17: empty/short data returns score 0 "no data" instead of crashing."""
def _rows(df): return df.to_dict("records") if hasattr(df,"to_dict") else list(df)
def volume_profile(df,bins=24):
    rows=_rows(df)
    if not rows: return None
    lo=min(float(r["low"]) for r in rows); hi=max(float(r["high"]) for r in rows)
    if hi<=lo: return None
    width=(hi-lo)/bins; vols=[0.0]*bins
    for r in rows:
        tp=(float(r["high"])+float(r["low"])+float(r["close"]))/3; idx=min(bins-1,int((tp-lo)/width)); vols[idx]+=float(r.get("volume",0) or 0)
    poc_i=max(range(bins),key=lambda i:vols[i]); total=sum(vols) or 1; target=total*0.70; acc=vols[poc_i]; a=b=poc_i
    while acc<target and (a>0 or b<bins-1):
        left=vols[a-1] if a>0 else -1; right=vols[b+1] if b<bins-1 else -1
        if right>=left: b+=1; acc+=vols[b]
        else: a-=1; acc+=vols[a]
    return {"poc":lo+width*(poc_i+0.5),"value_area_low":lo+width*a,"value_area_high":lo+width*(b+1)}
def vwap(df):
    rows=_rows(df); num=den=0.0
    for r in rows:
        tp=(float(r["high"])+float(r["low"])+float(r["close"]))/3; v=float(r.get("volume",0) or 0); num+=tp*v; den+=v
    return num/den if den else None
def long_volume_score(df):
    rows=_rows(df)
    if len(rows)<3: return 0,["volume: no data"],{"volume_profile":None,"vwap":None,"volume_ratio":None}
    vp=volume_profile(rows); vw=vwap(rows); close=float(rows[-1]["close"]); score=0; reasons=[]
    vols=[float(r.get("volume",0) or 0) for r in rows[-21:-1]]; avg=sum(vols)/len(vols) if vols else 0; last=float(rows[-1].get("volume",0) or 0)
    if avg and last>=1.8*avg: score+=8; reasons.append("volume expansion")
    if vw and close>vw: score+=5; reasons.append("above VWAP")
    if vp and close>vp["poc"]: score+=5; reasons.append("above POC")
    if vp and close<vp["value_area_low"]: score-=8; reasons.append("below value area")
    return score,reasons,{"volume_profile":vp,"vwap":vw,"volume_ratio":round(last/avg,2) if avg else None}
