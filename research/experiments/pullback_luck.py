"""Pullback family, step 7: could luck do this? Tests on DEEP and, for comparison, SWEEP (see pullback_final.py). No new variants.

    python pullback_luck.py

1. Time-shift test (1h): all signals of all coins are moved by one common random number of days (wrapping around 2020-2024),
   so the number of trades, the long/short mix, the exits and the clustering across coins stay the same, but the link to the
   market is broken. The share of shifts that do as well as the real rule is the chance of getting it by luck, before allowing
   for the number of rules tried.
2. Overlap: is DEEP a different trade from simply following the 4h trend?
"""
import numpy as np
import pandas as pd
import pullback_core as P
from pullback_core import lab
from pullback_final import RULES

END, SPAN = P.H2, P.H2 - lab.START
DAY = 86_400_000


def sims(name, shifts):
    v, x = RULES["1h"][name], None
    S, N = np.zeros((len(shifts), 3)), np.zeros((len(shifts), 3))             # all, long, short
    for sym in lab.MAJORS:
        b, D = P.load(sym, "1h", pine=True); x = P.exits(v, b["step"]); a = D["atr_1h"]
        ev, _ = P.signals(b, D, v); t0 = b["t"][ev["i"].to_numpy()]; d = ev["dir"].to_numpy()
        first = b["t"][max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], lab.START)))]
        for k, sh in enumerate(shifts):
            t = lab.START + (t0 - lab.START + sh) % SPAN
            ok = t >= first; i = np.searchsorted(b["t"], t[ok]); i = np.minimum(i, len(b["t"]) - 1)
            e = pd.DataFrame(dict(i=i, dir=d[ok])).sort_values("i", kind="stable")
            i = e["i"].to_numpy(); e["sl"] = b["c"][i] - e["dir"].to_numpy() * v["stop"] * a[i]
            tr = lab.one_at_a_time(lab.simulate(b, e, x, atr_series=a)); tr = tr[tr["filled"] & (tr["why"] != "END")]
            for c, q in enumerate((tr, tr[tr["dir"] == 1], tr[tr["dir"] == -1])):
                S[k, c] += q["net"].sum(); N[k, c] += len(q)
    return S / N


if __name__ == "__main__":
    rng = np.random.default_rng(12)
    shifts = np.concatenate([[0], rng.integers(30, SPAN // DAY - 30, 400) * DAY])
    for name in ("DEEP", "SWEEP"):
        m = sims(name, shifts); real, rnd = m[0], m[1:]
        for c, side in enumerate(("all", "long", "short")):
            print(f"{name:6s}{side:6s} real {real[c]:+.3f}   shifted: mean {rnd[:, c].mean():+.3f}, 95% below {np.percentile(rnd[:, c], 95):+.3f}, "
                  f"best {rnd[:, c].max():+.3f}   chance of luck {(rnd[:, c] >= real[c]).mean():.3f}", flush=True)
        eq, eqr = real[1:].mean(), rnd[:, 1:].mean(1)
        print(f"{name:6s}long and short weighted equally: real {eq:+.3f}, shifted mean {eqr.mean():+.3f}, chance of luck {(eqr >= eq).mean():.3f}")
    T = P.grid("1h", RULES["1h"], pine=True); f = {n: t[t["filled"] & (t["why"] != "END")] for n, t in T.items()}
    wk = pd.DataFrame({n: t.groupby(t["t"] // lab.WEEK)["net"].sum() for n, t in f.items()}).fillna(0)
    print("\ncorrelation of weekly results\n", wk.corr().round(2).to_string())
    for ref in ("any hour, strong 4h trend", "any hour, 4h trend", "SWEEP"):
        o = same = 0
        for sym, g in f["DEEP"].groupby("sym"):
            r = f[ref][f[ref]["sym"] == sym]; s, e, d = r["fill_i"].to_numpy(), r["exit_i"].to_numpy(), r["dir"].to_numpy()
            for fi, di in zip(g["fill_i"], g["dir"]):
                h = (s <= fi) & (e >= fi); o += h.any(); same += (h & (d == di)).any()
        print(f"DEEP entries made while a '{ref}' trade was open: {o / len(f['DEEP']):.0%} (same direction {same / len(f['DEEP']):.0%})")
