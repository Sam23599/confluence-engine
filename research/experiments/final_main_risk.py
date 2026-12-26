"""Main edition: how much to risk on shorts, and whether anything known at the signal separates good trades from weak ones on all
three development parts.   python -m experiments.final_main_risk"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, candidates as C
from evaluate import PARTS
from experiments.final_extras import job, PART
from experiments.final_scalp_risk import stat


def facts(j):
    """Readings at the signal candle for each trade of v2.2."""
    s, p = j; t = job(("v2.2", s, p)); b = lab.bars(s, "1h", PARTS[p][0]); i = t.i.to_numpy(); c = b["c"]
    A = lab.atr(b["h"], b["l"], c); d = t.dir.to_numpy()
    t["mom7"] = d * ((c - lab.shift(c, 168)) / (A * np.sqrt(168)))[i]; t["mom30"] = d * ((c - lab.shift(c, 720)) / (A * np.sqrt(720)))[i]
    t["atrpct"] = (100 * A / c)[i]; t["atr_rank"] = lab.prank(A / c, 720)[i]; x = C.place30(b)[i]; t["place30"] = np.where(d == 1, x, 1 - x)
    t["candle"] = d * ((c - b["o"]) / A)[i]; t["ext"] = d * ((c - lab.ema(c, 200)) / A)[i]; t["hour"] = (b["t"][i] // C.H) % 24
    return t


if __name__ == "__main__":
    T = {p: pd.concat(lab.pmap(facts, [(s, p) for s in PARTS[p][1]], 4)) for p in PART}
    for name, f in (("shorts at full risk", lambda t: np.ones(len(t))), ("shorts at half risk", lambda t: np.where(t.dir == 1, 1, .5)), ("shorts at a quarter", lambda t: np.where(t.dir == 1, 1, .25)), ("no shorts", lambda t: np.where(t.dir == 1, 1, 0.0))):
        print(f"{name:22s}| " + " | ".join(stat(T[p], f(T[p])) for p in PART))
    print("\naverage R by third of each reading (low / middle / high), thirds set on discovery")
    for col in ("mom7", "mom30", "atrpct", "atr_rank", "place30", "candle", "ext", "riskpct"):
        for st in ("B", "P"):
            q = T["discovery"][T["discovery"].setup == st][col].quantile([1 / 3, 2 / 3]).to_numpy(); o = []
            for p in PART:
                t = T[p][T[p].setup == st]; k = np.digitize(t[col], q); o.append(" ".join(f"{t.net[k == j].mean():+.2f}" for j in range(3)))
            print(f"  {col:9s} {st} | " + " | ".join(o))
