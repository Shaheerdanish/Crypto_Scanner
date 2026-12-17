"""Risk: ATR, position size, RR, volatility, daily loss, correlation cap.
Safety fix 2026-12-17: capped leverage now recomputes risk_amount; tp1=None rejected cleanly."""
def atr(df,period=14):
    rows=df.to_dict("records") if hasattr(df,"to_dict") else list(df); trs=[]
    for i in range(1,len(rows)):
        h,l,pc=float(rows[i]["high"]),float(rows[i]["low"]),float(rows[i-1]["close"]); trs.append(max(h-l,abs(h-pc),abs(l-pc)))
    return sum(trs[-period:])/min(period,len(trs)) if trs else 0
def position_size(equity,risk_pct,entry,stop,max_leverage=3):
    risk_amt=equity*risk_pct/100; dist=abs(entry-stop)
    if dist<=0 or entry<=0 or equity<=0: return {"ok":False,"reason":"bad entry/stop/equity"}
    qty=risk_amt/dist; notional=qty*entry; lev=notional/equity
    if lev>max_leverage: qty=equity*max_leverage/entry; notional=qty*entry; lev=max_leverage; risk_amt=qty*dist
    return {"ok":True,"qty":qty,"notional":notional,"leverage":round(lev,2),"risk_amount":round(risk_amt,4)}
def trade_allowed(entry,stop,tp1,atr_value,daily_loss_pct=0,open_positions=0,min_rr=1.5):
    if tp1 is None: return False,"no TP1 liquidity pool"
    risk=entry-stop
    if risk<=0: return False,"stop not below entry"
    if atr_value and risk<0.5*atr_value: return False,"SL too tight vs ATR, wick risk"
    if atr_value and risk>3*atr_value: return False,"SL too wide vs ATR, poor RR"
    if (tp1-entry)/risk<min_rr: return False,"TP1 below 1.5R"
    if daily_loss_pct>=2: return False,"daily loss limit 2% hit"
    if open_positions>=3: return False,"max 3 correlated positions"
    return True,"ok"
