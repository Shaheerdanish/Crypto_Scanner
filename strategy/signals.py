import pandas as pd
from strategy.market_structure import long_structure_score
from strategy.fvg import long_fvg_score
from strategy.order_block import long_ob_score
from strategy.volume_profile import long_volume_score
from strategy.liquidity import secure_long_levels

def _safe(row,key,default: float=0.0):
    try:
        v=row[key]
        return default if pd.isna(v) else float(v)
    except Exception:
        return default

def score_long(row,df=None):
    score=0; reasons=[]
    if _safe(row,"close")>_safe(row,"breakout_high",float("inf")): score+=15; reasons.append("breakout above 20-bar high")
    if _safe(row,"vol_spike")>=2.0: score+=15; reasons.append(f"volume spike {_safe(row,'vol_spike'):.2f}x")
    if _safe(row,"ema9")>_safe(row,"ema50"): score+=10; reasons.append("EMA9 above EMA50")
    if 55<=_safe(row,"rsi14")<=72: score+=10; reasons.append(f"RSI healthy {_safe(row,'rsi14'):.1f}")
    if _safe(row,"oi_chg_1h")>0.03: score+=10; reasons.append("OI rising 1h")
    # Missing funding gives NO free points now
    if "funding_z" in row and not pd.isna(row["funding_z"]) and float(row["funding_z"])<0.5:
        score+=5; reasons.append("funding not crowded long")
    if df is not None and len(df)>=20:
        for fn,cap in [(long_structure_score,15),(long_fvg_score,10),(long_ob_score,5),(long_volume_score,5)]:
            try:
                s,r,_=fn(df); score+=max(-10,min(cap,s)); reasons+=r
            except Exception as e:
                reasons.append(f"{fn.__name__} skipped: {e}")
    return max(0,min(100,int(round(score)))),reasons

def build_signal(df,symbol,min_score=75):
    if df is None or len(df)==0:
        return {"symbol":symbol,"side":"NO_TRADE","score":0,"entry":None,"stop_loss":None,"tp1":None,"tp2":None,"reasons":["empty data"],"invalidation":"no data"}
    row=df.iloc[-1]; score,reasons=score_long(row,df)
    entry=float(row["close"]); atr_value=_safe(row,"atr14")
    if score<min_score:
        return {"symbol":symbol,"side":"NO_TRADE","score":score,"entry":entry,"stop_loss":None,"tp1":None,"tp2":None,"reasons":reasons,"invalidation":"Score below threshold"}
    levels=secure_long_levels(entry,df,atr_value)
    if not levels.get("ok"):
        return {"symbol":symbol,"side":"NO_TRADE","score":score,"entry":entry,"stop_loss":levels.get("stop"),"tp1":levels.get("tp1"),"tp2":None,"reasons":reasons+[levels.get("reason","levels rejected")],"invalidation":"No secure liquidity TP / RR"}
    return {"symbol":symbol,"side":"LONG","score":score,"entry":entry,"stop_loss":levels["stop"],"tp1":levels["tp1"],"tp2":levels["tp2"],"rr1":levels["rr1"],"rr2":levels["rr2"],"reasons":reasons,"invalidation":"15m close below stop loss"}
