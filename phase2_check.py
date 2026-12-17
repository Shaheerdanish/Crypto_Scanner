"""Phase 2 check: run from D:\\crypto-signal-bot\\  ->  python phase2_check.py

phase1_check.py does NOT import signals.py or scan_once.py, so ALL PASS there
proves nothing about Phase 2. This file checks Phase 2 only.
Read-only: changes nothing, sends nothing, no network. Paste full output back.
"""
import os
import py_compile
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

fails = []


def check(name, fn):
    try:
        result = fn()
        ok = result is not False
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {result}")
        if not ok:
            fails.append(name)
    except Exception as e:
        fails.append(name)
        print(f"FAIL  {name}: {type(e).__name__}: {e}")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read()


def main():
    print(f"Project root detected: {ROOT}")
    print("If that is NOT D:\\crypto-signal-bot, move phase2_check.py there first.\n")

    # 1. Files exist and compile (scan_once is compiled, not imported,
    #    so missing telegram/config locally cannot crash this check)
    for path in ("strategy/signals.py", "scan_once.py", "data/coinfuty.py"):
        check(f"exists {path}", lambda p=path: os.path.isfile(os.path.join(ROOT, p)))
        check(f"compiles {path}",
              lambda p=path: bool(py_compile.compile(os.path.join(ROOT, p), doraise=True)))

    # 2. Old Phase 2 mistakes must be gone from scan_once.py
    scan = read("scan_once.py") if os.path.isfile(os.path.join(ROOT, "scan_once.py")) else ""
    check("scan_once imports data.coinfuty (not _old_backup)",
          lambda: "from data.coinfuty import" in scan and "coinfuty_old_backup" not in scan)
    check("scan_once has NO fixed +10%/+25% TP",
          lambda: "1.10" not in scan and "1.25" not in scan)
    check("scan_once sends best 3 alerts first (sorted by score)",
          lambda: "sorted(alerts" in scan)
    check("scan_once has no hardcoded chat id default",
          lambda: 'os.getenv("TELEGRAM_CHAT_ID")' in scan)

    # 3. signals.py behaviour on synthetic data (your add_features columns)
    def signals_tests():
        import pandas as pd
        from strategy.signals import build_signal

        empty = build_signal(pd.DataFrame(), "BTC/USDT")
        assert empty["side"] == "NO_TRADE" and empty["score"] == 0, empty

        rows = []
        for i in range(80):
            base = 90 + i * 0.15
            rows.append(dict(open=base, high=base + 2, low=base - 1, close=base + 1,
                             volume=100 + i, breakout_high=100, vol_spike=2.5,
                             ema9=104, ema50=100, rsi14=65, oi_chg_1h=0.05,
                             funding_z=0.0, atr14=1.0))
        rows[-1].update(close=105.0, high=105.5, low=104.5, open=104.0)
        sig = build_signal(pd.DataFrame(rows), "BTC/USDT")
        assert 0 <= sig["score"] <= 100, sig
        assert sig["side"] in ("LONG", "NO_TRADE"), sig
        if sig["side"] == "LONG":
            assert sig["stop_loss"] < sig["entry"] < sig["tp1"], sig
        return f"empty=NO_TRADE, synthetic score={sig['score']} side={sig['side']}"

    check("signals build_signal empty + synthetic", signals_tests)

    # 4. Coinfuty: unrecognised fields must NOT count as confirmation
    def coinfuty_tests():
        from data.coinfuty import coinfuty_long_score

        assert coinfuty_long_score(None)[2]["data"] is False
        assert coinfuty_long_score({})[2]["data"] is False
        # The 2026-12-17 bug: this used to return data=True with bonus 0,
        # so an alert could fire claiming Coinfuty confirmation it never had.
        score, _reasons, cdata = coinfuty_long_score({"symbol": "BTC"})
        assert cdata["data"] is False, f"unrecognised row counted as data: {cdata}"
        good = coinfuty_long_score({"oi_change_24h": 5, "funding_rate": 0.01,
                                     "long_short_ratio": 0.8, "volume_change_24h": 10})
        assert good[2]["data"] is True and good[0] == 24, good
        crowded = coinfuty_long_score({"oi_change_24h": -5, "funding_rate": 0.09,
                                        "long_short_ratio": 1.6, "volume_change_24h": -10})
        assert crowded[0] == -18, crowded
        return "no-data=WATCH, unrecognised=WATCH, good=+24, crowded=-18"

    check("coinfuty confirmation rules", coinfuty_tests)

    print()
    if fails:
        print(f"RESULT: NOT READY - {len(fails)} FAIL -> {fails}")
        print("Do NOT push. Paste this full output back, fix only the FAIL lines.")
        sys.exit(1)
    print("RESULT: ALL PASS - Phase 2 safe to push after doctor + phase1_check also pass.")
    print("Next: git add, commit, push, then ONE manual workflow run and paste the log.")


if __name__ == "__main__":
    main()
