"""Last choice for the main edition: stop, trail and first take-profit. Run on all three development parts, 1h chart."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import candidates as C, lab
from evaluate import run

CASES = {"3/8 (v2.2)": {}, "3/8 half at 1R": dict(tp1R=1.0), "3/8 half at 1.5R": dict(tp1R=1.5), "3/8 half at 2R": dict(tp1R=2.0),
         "3/6": dict(trail=6.0), "3/10": dict(trail=10.0), "3/12": dict(trail=12.0), "2/8": dict(stop=2.0), "4/8": dict(stop=4.0), "4/10": dict(stop=4.0, trail=10.0),
         "5/8 half at .75R": dict(stop=5.0, tp1R=.75), "3/8 longs only": dict(side="long"), "3/8 shorts only": dict(side="short"),
         "P only": dict(setups="P"), "B only": dict(setups="B")}

if __name__ == "__main__":
    for name, a in CASES.items():
        out = []
        for part in ("discovery", "valid-time", "valid-coins"):
            t = run(f"grid {name}", C.main_rule, "1h", part, family="final-main", quiet=True, workers=5, short_rules=True, **a)
            r = lab.summary(t); out.append(f"{r['net']:+.3f} win {r['win']:.0f}% PF {r['pf']:.2f} t {r['t']:.1f} {r['per_year']:.0f}/yr {r['net'] * r['per_year']:+5.1f}R/yr")
        print(f"{name:20s} | " + " | ".join(out), flush=True)
