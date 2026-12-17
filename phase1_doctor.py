"""Phase 1 doctor - run from D:\\crypto-signal-bot\\  ->  python phase1_doctor.py
Read-only: creates, deletes and changes NOTHING. It tells you exactly which
Phase 1 files are missing or in the wrong folder, one by one, instead of
crashing on the first missing import like phase1_check.py does.
Paste the full output back in chat.
"""
import importlib
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# (relative path, module, functions that must exist or None)
EXPECTED = [
    ("strategy/__init__.py", None, None),
    ("strategy/market_structure.py", "strategy.market_structure", ["long_structure_score"]),
    ("strategy/liquidity.py", "strategy.liquidity", ["secure_long_levels", "liquidity_sweep", "equal_highs"]),
    ("strategy/fvg.py", "strategy.fvg", ["long_fvg_score"]),
    ("strategy/order_block.py", "strategy.order_block", ["long_ob_score"]),
    ("strategy/volume_profile.py", "strategy.volume_profile", ["long_volume_score"]),
    ("strategy/multi_timeframe.py", "strategy.multi_timeframe", ["mtf_long_score"]),
    ("strategy/risk.py", "strategy.risk", ["atr", "position_size", "trade_allowed"]),
    ("data/__init__.py", None, None),
    ("data/coinfuty.py", "data.coinfuty", ["coinfuty_long_score"]),
    ("backtest/__init__.py", None, None),
    ("backtest/walk_forward.py", "backtest.walk_forward", ["run_walk_forward"]),
    ("journal/__init__.py", None, None),
    ("journal/trade_journal.py", "journal.trade_journal", ["grade"]),
    ("phase1_check.py", None, None),
]

# Files that existed in the working bot before Phase 1: replacing them can
# remove old functions the bot still imports. Doctor flags them for backup.
REPLACE_WITH_CARE = {"strategy/risk.py", "data/coinfuty.py"}


def find_elsewhere(filename):
    """Look for a misplaced copy anywhere under the project (max depth 3)."""
    hits = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git", "venv", ".venv")]
        if dirpath[len(ROOT):].count(os.sep) > 3:
            dirnames[:] = []
            continue
        if filename in filenames:
            hits.append(os.path.relpath(os.path.join(dirpath, filename), ROOT))
    return hits


def main():
    print(f"Project root detected: {ROOT}")
    print("If that is NOT D:\\crypto-signal-bot, move phase1_doctor.py there first.\n")

    missing, wrong_place, broken = [], [], []

    for rel, module, funcs in EXPECTED:
        path = os.path.join(ROOT, *rel.split("/"))
        if not os.path.isfile(path):
            elsewhere = [] if rel.endswith("__init__.py") else [
                h for h in find_elsewhere(os.path.basename(rel))
                if h.replace(os.sep, "/") != rel]
            if elsewhere:
                wrong_place.append((rel, elsewhere))
                print(f"MISPLACED  {rel}  -> found at: {', '.join(elsewhere)}  (move it, do not copy twice)")
            else:
                missing.append(rel)
                note = "  (create empty file)" if rel.endswith("__init__.py") else ""
                print(f"MISSING    {rel}{note}")
            continue

        if module is None:
            print(f"OK         {rel}")
            continue

        # Import one module at a time so one failure never hides the rest.
        try:
            mod = importlib.import_module(module)
        except Exception as e:
            broken.append(rel)
            print(f"BROKEN     {rel}  import error: {type(e).__name__}: {e}")
            continue

        absent = [f for f in (funcs or []) if not hasattr(mod, f)]
        if absent:
            broken.append(rel)
            extra = ""
            if rel in REPLACE_WITH_CARE:
                extra = "  <-- this is your OLD file. Back it up (rename *_old_backup.py) BEFORE replacing, then paste the error/output in chat so old functions can be merged."
            print(f"OLD/WRONG  {rel}  missing function(s): {', '.join(absent)}{extra}")
        else:
            print(f"OK         {rel}")

    print()
    if missing or wrong_place or broken:
        print(f"RESULT: NOT READY - {len(missing)} missing, {len(wrong_place)} misplaced, {len(broken)} old/broken.")
        print("Fix ONLY the lines above, in order. Do NOT push. Do NOT run phase1_check.py yet.")
        print("Then run:  python phase1_doctor.py   again and paste the full output.")
        sys.exit(1)

    print("RESULT: ALL 15 FILES IN PLACE AND IMPORTING.")
    print("Now run:  python phase1_check.py   and paste its full output.")
    print("Still do NOT push until Phase 2 checks signals.py + scan_once.py.")


if __name__ == "__main__":
    main()
