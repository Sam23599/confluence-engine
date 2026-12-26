"""Skill in each half on its own, skill by trail width, dependence on a few big trades.   python experiments/ceiling_recent.py

Uses the time-slide test of ceiling_shift.py, but slides only inside the window that is tested.
"""
import ceiling_shift as S
from ceiling_shift import *
from ceiling_plateau import momentum, pullback, trails

HALVES = {"2020-22": ("2020-01-01", "2023-01-01"), "2023-24": ("2023-01-01", "2025-01-01")}


def window(ent, a, b):
    return {s: (ct[(ct >= a) & (ct < b)], w[(ct >= a) & (ct < b)]) for s, (ct, w) in ent.items()}


def slide(ent, D, a, b, x=TRAIL, n=150, seed=5):
    """(real, mean of slides, sd of slides, share of slides at least as good); index 0 all, 1 long, 2 short"""
    e0 = window(ent, a, b); real = fast(e0, D, x=x); rng = np.random.default_rng(seed); out = []
    first = {s: max(a, int(D[s][0]["t"][0]) + 1008 * HOUR) for s in ent}; gap = 45 * 24
    for off in rng.integers(gap, (b - a) // HOUR - gap, n) * HOUR:
        e = {}
        for s, (ct, w) in e0.items():
            q = a + (ct - a + off) % (b - a); k = q >= first[s]; e[s] = (q[k], w[k])
        out.append(fast(e, D, x=x))
    o = np.array(out); return real, o.mean(0), o.std(0), (o[:, :3] >= np.array(real[:3])).mean(0)


def say(nm, r):
    real, m, sd, p = r
    print(f"{nm:46s} real {real[0]:+.3f} (n {real[3]}) without timing {m[0]:+.3f}  skill {real[0] - m[0]:+.3f} = {(real[0] - m[0]) / sd[0]:+.1f} sd (p {p[0]:.2f}) | long skill {real[1] - m[1]:+.3f} (p {p[1]:.2f})  short skill {real[2] - m[2]:+.3f} (p {p[2]:.2f})", flush=True)


if __name__ == "__main__":
    ms = lambda d: int(pd.Timestamp(d, tz="UTC").timestamp() * 1000)
    Z = load("1h"); E = {}
    for col in ("trees_4h", "trees_1d"):
        thr = thresholds(Z, col, .90); E["model " + col] = ({s: model_entries(s, "1h", col, thr) for s in lab.MAJORS}, "1h")
    E["A 7d+30d momentum"] = ({s: momentum(s, "4h", (7, 30), .5) for s in lab.MAJORS}, "4h")
    E["A looser, > 0.25"] = ({s: momentum(s, "4h", (7, 30), .25) for s in lab.MAJORS}, "4h")
    E["B 5d breakout + 4h trend"] = ({s: entries(s, "4h", 5, True) for s in lab.MAJORS}, "4h")
    E["C trend + btc pullback"] = ({s: pullback(s) for s in lab.MAJORS}, "1h")
    D = {src: prepared("1h", src) for src in ("1h", "4h")}
    print("--- each half on its own")
    for nm, (e, src) in E.items():
        for h, (a, b) in HALVES.items():
            say(f"{nm}, {src} exits, {h}", slide(e, D[src], ms(a), ms(b)))
    print("--- trail width, whole period")
    for nm in ("A 7d+30d momentum", "B 5d breakout + 4h trend", "C trend + btc pullback"):
        e, src = E[nm]
        for m in (3, 5, 7, 10):
            say(f"{nm}, trail {m}", slide(e, D[src], ms("2020-01-01"), ms("2025-01-01"), trails(m), 100))
    print("--- shape of the results (1h chart)")
    for nm in ("A 7d+30d momentum", "B 5d breakout + 4h trend", "C trend + btc pullback", "model trees_1d"):
        e, src = E[nm]; tr = lab.one_at_a_time(pd.concat([trade(s, "1h", *e[s], src) for s in lab.MAJORS])); t = tr[tr.filled & (tr.why != "END")].sort_values("net").reset_index(drop=True)
        v = t.net.to_numpy(); n = len(v); y = pd.to_datetime(t.t, unit="ms"); mon = t.net.groupby(y.dt.to_period("M")).sum(); cum = mon.cumsum()
        print(f"{nm}: total {v.sum():.0f}R; best 1% of trades give {100 * v[-n // 100:].sum() / v.sum():.0f}%, best 5% {100 * v[-n // 20:].sum() / v.sum():.0f}%; net without the best 1% {v[:-(n // 100)].mean():+.3f}, without best 5% {v[:-(n // 20)].mean():+.3f}; "
              f"median {np.median(v):+.2f}; months up {100 * (mon > 0).mean():.0f}%; worst fall {(cum.cummax() - cum).max():.0f}R")
        print("    long by year ", {int(k): round(float(q), 2) for k, q in t[t.dir > 0].net.groupby(y.dt.year).mean().items()}, " short by year", {int(k): round(float(q), 2) for k, q in t[t.dir < 0].net.groupby(y.dt.year).mean().items()})
        print("    by coin", {s[:-4]: round(float(q), 2) for s, q in t.groupby("sym").net.mean().items()}, flush=True)
