"""Second look at the validation data, list fixed before running (26 December 2026, 05:30 IST).
    python validate_round2.py discovery | valid-time | valid-coins"""
import sys
import candidates as C, lab
from evaluate import run

LIST = [
    ("s  strict trend, 1.0 (s1.0)", C.scalp, "5m", {}), ("s  strict trend, 1.25", C.scalp, "5m", dict(k=1.25)),
    ("s  above EMA200, 1.0", C.scalp, "5m", dict(trend="ma")), ("s  above EMA200, target half the fall", C.scalp, "5m", dict(trend="ma", target=.5)),
    ("s  above EMA200, two marks", C.scalp, "5m", dict(trend="ma", target=.75, tp1=.25)),
    ("s  strict trend, target half the fall", C.scalp, "5m", dict(target=.5)), ("s  strict trend, two marks", C.scalp, "5m", dict(target=.75, tp1=.25)),
    ("s  weekend 0.5 only", C.scalp, "5m", dict(parts="W")), ("s  evening buy only", C.scalp, "5m", dict(parts="E")),
    ("s  mixed market 1.25 only", C.scalp, "5m", dict(parts="M")), ("s  hot-market fall only", C.scalp, "5m", dict(parts="H")),
    ("s  whole book F+W+E", C.scalp, "5m", dict(parts="FWE")), ("s  whole book F+W+E", C.scalp, "15m", dict(parts="FWE")),
    ("s  above EMA200, 1.0", C.scalp, "15m", dict(trend="ma")), ("s  above EMA200, target half the fall", C.scalp, "15m", dict(trend="ma", target=.5)),
    ("m  B+P stop 3 trail 8 (v2.1)", C.main_rule, "1h", {}), ("m  same with short rules", C.main_rule, "1h", dict(short_rules=True)),
    ("m  B+P stop 5 score exit", C.main_rule, "1h", dict(exit_="score", stop=5.0)),
    ("m  same with short rules", C.main_rule, "1h", dict(exit_="score", stop=5.0, short_rules=True)),
    ("m  B+P stop 5 score exit, half at 0.75R", C.main_rule, "1h", dict(exit_="score", stop=5.0, tp1R=.75)),
    ("m  P only stop 3 trail 8", C.main_rule, "1h", dict(setups="P")), ("m  B only stop 3 trail 8 (v2.0)", C.main_rule, "1h", dict(setups="B")),
    ("m    random with trend, score exit", C.random_score_exit, "1h", {}), ("m    random with trend 3/8, sparse", C.random_trend, "1h", dict(per_day=.2)),
]

if __name__ == "__main__":
    part = sys.argv[1]
    for name, fn, tf, kw in LIST:
        t = run(name, fn, tf, part, family="round2", workers=5, **kw)
        f = t[t.filled & (t.why != "END")]; g = lambda d: f"{f[f.dir == d].net.mean():+.3f} ({(f.dir == d).sum()})" if (f.dir == d).any() else "-"
        extra = "  ".join(f"{k}:{v.net.mean():+.2f}({len(v)})" for k, v in f.groupby("kind")) if "kind" in f else ""
        print(f"          long {g(1)}  short {g(-1)}   {extra}", flush=True)
