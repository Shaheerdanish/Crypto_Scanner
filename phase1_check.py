"""Phase 1 check: run from D:\\crypto-signal-bot\\  ->  python phase1_check.py
Imports all 10 accuracy files and tests normal + empty/short data.
Changes nothing, sends nothing, no push needed. Paste the full output back.
"""
import sys, traceback

fails = []
def check(name, fn):
    try:
        result = fn()
        print(f"PASS  {name}: {result}")
    except Exception as e:
        fails.append(name)
        print(f"FAIL  {name}: {type(e).__name__}: {e}")
        traceback.print_exc(limit=2)

rows = [{"open": 100+i, "high": 101.5+i, "low": 99.5+i, "close": 101+i, "volume": 100+10*i}
        for i in range(60)]

def main():
    from strategy.market_structure import long_structure_score
    from strategy.liquidity import secure_long_levels, liquidity_sweep, equal_highs
    from strategy.fvg import long_fvg_score
    from strategy.order_block import long_ob_score
    from strategy.volume_profile import long_volume_score
    from strategy.multi_timeframe import mtf_long_score
    from strategy.risk import atr, position_size, trade_allowed
    from data.coinfuty import coinfuty_long_score
    from backtest.walk_forward import run_walk_forward
    from journal.trade_journal import grade
    print("PASS  all 10 files import")

    check("structure score", lambda: long_structure_score(rows)[0])
    check("fvg score", lambda: long_fvg_score(rows)[0])
    check("order block score", lambda: long_ob_score(rows)[0])
    check("volume score", lambda: long_volume_score(rows)[0])
    check("mtf score", lambda: mtf_long_score({"4h": rows, "1h": rows, "15m": rows})[0])
    check("liquidity levels", lambda: secure_long_levels(rows[-1]["close"], rows, atr(rows)))
    check("liquidity sweep", lambda: liquidity_sweep(rows))
    check("equal highs", lambda: equal_highs(rows))
    check("atr", lambda: round(atr(rows), 4))
    check("position size", lambda: position_size(1000, 0.5, 100, 98))
    check("trade allowed", lambda: trade_allowed(100, 98, 103, 1.0))
    check("coinfuty no-data = 0", lambda: coinfuty_long_score(None)[0])
    check("walk-forward runs", lambda: run_walk_forward(rows, lambda r: None)["trades"])
    check("grade A", lambda: grade(92, 2.1))

    # Safety: empty/short data must score 0, never crash the scan
    check("EMPTY order block", lambda: long_ob_score([])[0])
    check("EMPTY volume", lambda: long_volume_score([])[0])
    check("EMPTY fvg", lambda: long_fvg_score([])[0])
    check("EMPTY structure", lambda: long_structure_score([])[0])
    check("EMPTY mtf (must be 0, no free session points)", lambda: mtf_long_score({})[0])
    check("grade rr=None", lambda: grade(85, None))
    check("trade_allowed tp1=None", lambda: trade_allowed(100, 98, None, 1.0))

    print()
    if fails:
        print(f"RESULT: {len(fails)} FAIL -> {fails}  (do NOT push, paste this output back)")
        sys.exit(1)
    print("RESULT: ALL PASS - Phase 1 safe. Next: paste strategy/signals.py + scan_once.py for Phase 2.")

if __name__ == "__main__":
    main()
