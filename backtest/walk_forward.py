"""Walk-forward backtest helper: fees/slippage, no lookahead by design.
Signal function receives only candles up to i, returns dict or None with
entry/stop/tp1. Future candles only decide outcome."""
def run_walk_forward(rows,signal_fn,fee_pct=0.05,slippage_pct=0.05,max_hold=96):
    trades=[]; i=50
    while i<len(rows)-1:
        sig=signal_fn(rows[:i+1])
        if not sig or not sig.get("ok"): i+=1; continue
        entry=sig["entry"]*(1+slippage_pct/100); stop=sig["stop"]; tp=sig["tp1"]; outcome="timeout"; exit_price=float(rows[min(len(rows)-1,i+max_hold)]["close"])
        for j in range(i+1,min(len(rows),i+max_hold+1)):
            if float(rows[j]["low"])<=stop: outcome="loss"; exit_price=stop; i=j; break
            if float(rows[j]["high"])>=tp: outcome="win"; exit_price=tp; i=j; break
        else: i+=max_hold
        pnl=(exit_price-entry)/entry*100-2*fee_pct
        trades.append({"outcome":outcome,"pnl_pct":round(pnl,3),"rr":sig.get("rr1")}); i+=1
    wins=sum(t["outcome"]=="win" for t in trades)
    return {"trades":len(trades),"win_rate":round(wins/len(trades)*100,1) if trades else 0,"total_pnl_pct":round(sum(t["pnl_pct"] for t in trades),2),"details":trades}
