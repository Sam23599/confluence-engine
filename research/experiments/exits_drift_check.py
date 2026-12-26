"""Would slow exits still win if the coins had not gone up? Each coin's average drift from 2020 to 2024 is taken out of its
candles (so it ends where it started), signals and ATRs are rebuilt on that series, and the same exit plans are compared.

    python exits_drift_check.py          1h chart, trend and random entries

A diagnostic on altered prices, not a tradable variant: the drift taken out is only known afterwards.
"""
import numpy as np
import exits_bench as X, lab
from exits_bench import Plan

PLANS = {"target 2R": Plan(tp1=2, f1=1), "trail 5 (base)": Plan(trail=5), "trail 10": Plan(trail=10),
         "stop 6 trail 10": Plan(stop=6, trail=10), "close beyond 60h low": Plan(don=60), "time 7d": Plan(days=7)}


def flat_coin(sym, tf="1h"):
    C = X.Coin(sym, tf)
    b, k = C.b, C.b["t"] >= lab.START
    t, lc = b["t"][k], np.log(b["c"][k])
    mu = (lc[-1] - lc[0]) / (t[-1] - t[0])
    f = np.exp(-mu * (b["t"] - t[0]))
    for x in "ohlc":
        b[x] = b[x] * f
    z = lab.htf({**b, "v": f, "qv": f, "n": f, "tb": f}, "4h")
    hc = z["c"]; e20, e50, e200 = (lab.ema(hc, n) for n in (20, 50, 200))
    C.tr4 = lab.up((np.sign(hc - e50) + np.sign(e20 - e50) + np.sign(hc - e200)) / 3, z["map"])
    C.atr["chart"] = C.atr["1h"] = lab.atr(b["h"], b["l"], b["c"])
    C.atr["4h"] = lab.up(lab.atr(z["h"], z["l"], hc), z["map"])
    return C, mu * 86_400_000


if __name__ == "__main__":
    coins = [flat_coin(s) for s in lab.MAJORS]
    print("average drift taken out, % per day:", {C.sym[:-4]: round(100 * m, 2) for C, m in coins})
    for kind in ("trend", "random"):
        res = {n: X.pd.concat([lab.one_at_a_time(C.trades(C.entries(kind), p)) for C, _ in coins], ignore_index=True) for n, p in PLANS.items()}
        X.report("1h", kind + " (drift removed)", PLANS, res)
