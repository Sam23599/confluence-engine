"""Last choice for the scalp edition: which fall size in which market, and which exit. Run on all three development parts."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import candidates as C, lab
from evaluate import run

SIZE = {"up 1.0": dict(parts="F"), "up 1.0 + mixed 1.25": dict(parts="FM"), "up 1.25 + mixed 1.25": dict(parts="FM", k=1.25),
        "up 1.0 + mixed 1.25 + weekend .5": dict(parts="FMW"), "up 1.25 + mixed 1.25 + weekend .75": dict(parts="FMW", k=1.25, k_week=.75)}
EXIT = {"4h": {}, "two marks": dict(target=.75, tp1=.25), "half-fall target": dict(target=.5)}

if __name__ == "__main__":
    for tf in ("5m", "15m"):
        for s, a in SIZE.items():
            for e, x in EXIT.items():
                if tf == "15m" and (e != "4h" or "weekend" in s): continue
                out = []
                for part in ("discovery", "valid-time", "valid-coins"):
                    t = run(f"grid {s} | {e}", C.scalp, tf, part, family="final-scalp", quiet=True, workers=5, **a, **x)
                    r = lab.summary(t); out.append(f"{r['net']:+.3f} win {r['win']:.0f}% PF {r['pf']:.2f} t {r['t']:.1f} {r['per_year']:.0f}/yr {r['net'] * r['per_year']:+.1f}R/yr")
                print(f"{tf} {s:36s} {e:17s} | " + " | ".join(out), flush=True)
