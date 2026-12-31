"""Checks that routine/morning.md still contains every rule and step name."""
import pathlib, sys
REQUIRED = ["STRATEGY RULE", "CALENDAR RULE", "CLEAN CALENDAR RULE", "EVERYTHING-IN-THE-APP RULE",
            "RECONCILE RULE", "CALC RULE", "TRADES RULE", "LIVE PRICES RULE", "TELEGRAM RULE",
            "REPO RULE", "ORDER RULE", "STEP 0", "STEP 0.5", "STEP 1 ", "STEP 1.5", "STEP 1.7", "STEP 2 ",
            "STEP 2.5", "STEP 3"]
text = (pathlib.Path(__file__).resolve().parent.parent / "routine" / "morning.md").read_text(encoding="utf-8")
missing = [r for r in REQUIRED if r not in text]
if missing:
    print("missing rules:", ", ".join(missing)); sys.exit(1)
print(f"ok: {len(REQUIRED)} rules present")
