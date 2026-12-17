"""Trade journal CSV + setup grading + winrate by setup. Stdlib only.
Safety fix 2026-12-17: grade() with rr=None returns "C - skip" instead of crashing."""
import csv,os
FIELDS=["time","symbol","setup","score","entry","stop","tp1","tp2","rr","coinfuty","result","pnl_pct","mistake"]
def grade(score,rr):
    if score is None or rr is None: return "C - skip"
    if score>=90 and rr>=2: return "A"
    if score>=80 and rr>=1.5: return "B"
    return "C - skip"
def log_trade(path,row):
    exists=os.path.exists(path)
    with open(path,"a",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS)
        if not exists: w.writeheader()
        w.writerow({k:row.get(k,"") for k in FIELDS})
def winrate_by_setup(path):
    if not os.path.exists(path): return {}
    stats={}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r.get("result") not in ("win","loss"): continue
            s=stats.setdefault(r.get("setup","unknown"),{"win":0,"loss":0}); s[r["result"]]+=1
    return {k:{**v,"win_rate":round(v["win"]/(v["win"]+v["loss"])*100,1)} for k,v in stats.items()}
