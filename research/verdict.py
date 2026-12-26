"""Applies the pass mark in VERSIONS.md to the locked-box scoreboard. Written before the box was opened.
    python verdict.py        after  scoreboard.py lock-2026 ..."""
import json, os

EXPECTED = {"v2.3 on 1h": 0.15, "s1.5 on 5m": 0.10}             # average per unit of risk to plan with


def verdict(row):
    want, mean, lo, hi = EXPECTED[row["version"]], row.get("per_risk"), row.get("low5"), row.get("high95")
    if mean is None or row["trade_weeks"] < 15: return "not proven: too few weeks with a trade"
    if mean < 0 and hi < want: return "FAIL"
    if mean >= want and lo > 0: return "PASS"
    return "in line, not proven"


if __name__ == "__main__":
    for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "scoreboard.json"))):
        if r["part"] == "lock-2026" and r["version"] in EXPECTED:
            print(f"{r['version']}: {r['trades']} trades in {r.get('trade_weeks', 0)} weeks, {r.get('per_risk', float('nan')):+.3f} R per unit of risk, "
                  f"90% range {r.get('low5', float('nan')):+.3f} to {r.get('high95', float('nan')):+.3f}, expected {EXPECTED[r['version']]:+.2f} -> {verdict(r)}")
