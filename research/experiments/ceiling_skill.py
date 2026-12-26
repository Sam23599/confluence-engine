"""Contenders on the 1h chart with 4h-sized exits, each measured against entries without skill.

    python experiments/ceiling_skill.py

Three numbers per contender:
  net          after costs, one position per coin
  over drift   net minus the average of ALL entry moments of that coin and side over 2020-2024. Removes "crypto went up"
  over quarter the same but only against moments of the same calendar quarter. Also removes picking the right side for
               the quarter, so only the entry timing is left (a very strict test for a trend follower)
Errors treat calendar months as independent, because these trades last days and coins move together.
"""
from ceiling_width import *

MONTH = 30.44 * 86_400_000


def tstat(v, t, block=MONTH):
    _, k = np.unique((t // block).astype(int), return_inverse=True); m = v.mean()
    e = np.bincount(k, v - m); return m / (np.sqrt((e ** 2).sum()) / len(v)) if len(v) > 9 else np.nan


def base_table(tf, src, stop=3.0, x=TRAIL):
    """average result of entering at every candle, by coin, side and quarter"""
    v = []
    for s in lab.MAJORS:
        for q in (1, -1):
            r = trade(s, tf, *every(s, tf, lambda n: np.full(n, q)), src, stop, x); r = r[r.filled & (r.why != "END")]
            v.append(pd.DataFrame(dict(sym=s, dir=q, q=r.t.to_numpy() // int(91.3 * 86_400_000), net=r.net.to_numpy())))
    v = pd.concat(v)
    return v.groupby(["sym", "dir"]).net.mean(), v.groupby(["sym", "dir", "q"]).net.mean()


def verdict(tr, base):
    r = tr[tr.filled & (tr.why != "END")]; n, t = r.net.to_numpy(), r.t.to_numpy()
    a = n - base[0].reindex(pd.MultiIndex.from_arrays([r.sym, r.dir])).to_numpy()
    b = n - base[1].reindex(pd.MultiIndex.from_arrays([r.sym, r.dir, r.t // int(91.3 * 86_400_000)])).to_numpy()
    y = pd.to_datetime(r.t, unit="ms").dt.year.to_numpy(); L = r.dir.to_numpy() > 0; k = np.isfinite(b)
    f = lambda v, m: f"{v[m].mean():+.3f}"
    return (f"       net t(month) {tstat(n, t):+.1f} | over drift {a.mean():+.3f} (t {tstat(a, t):+.1f}) long {f(a, L)} short {f(a, ~L)} "
            f"20-22 {f(a, y <= 2022)} 23-24 {f(a, y >= 2023)} | over quarter {b[k].mean():+.3f} (t {tstat(b[k], t[k]):+.1f}) long {f(b, L & k)} short {f(b, ~L & k)}")


def model_entries(s, tf, col, thr):
    z = np.load(f"{TMP}/pred_{tf}_{s}.npz"); b = lab.bars(s, tf)
    ev = signals({"t": z["t"], col: z[col]}, b, np.ones(len(b["t"])), col, thr)
    return b["t"][ev.i.to_numpy()] + b["step"], ev.dir.to_numpy()


def rule_entries(s, tf, rule):
    b, d = data(s, tf); side = np.zeros(len(d), int)
    ok = (b["t"] >= lab.START) & (np.arange(len(d)) >= lab.WARMUP[tf]) & np.isfinite(d.atr.to_numpy())
    for q in (1, -1):
        side[ok & rule(lambda k: d[k].to_numpy(float) * q, lambda n: new_extreme(b, n) == q)] = q
    i = np.flatnonzero(side); return b["t"][i] + b["step"], side[i]


def test(name, entries_of, base, tf="1h", src="4h", stop=3.0, x=TRAIL, **p):
    tr = lab.one_at_a_time(pd.concat([trade(s, tf, *entries_of(s), src, stop, x) for s in lab.MAJORS]))
    r = lab.trial("ceiling", name, tr, dict(chart=tf, exits=src, stop=stop, trail=x.trail_atr, **p))
    print("      ", sides(tr), r["by_year"]); print(verdict(tr, base), flush=True); return tr


if __name__ == "__main__":
    from ceiling_ic import load
    base = {src: base_table("1h", src) for src in ("1h", "4h")}
    for src in base:
        print(f"entering at every hour, {src} exits: long {base[src][0].xs(1, level=1).mean():+.3f}  short {base[src][0].xs(-1, level=1).mean():+.3f}")
    Z = load("1h")
    for col in ("trees_4h", "trees_1d", "trees_3d"):
        thr = thresholds(Z, col, .90)
        for src in ("1h", "4h"):
            if src == "4h":
                test(f"1h {col} top 10%, 4h exits", lambda s: model_entries(s, "1h", col, thr), base[src], src=src)
            else:
                tr = lab.one_at_a_time(pd.concat([trade(s, "1h", *model_entries(s, "1h", col, thr), src) for s in lab.MAJORS]))
                print(f"(already counted) 1h {col} top 10%, 1h exits: net {tr.net.mean():+.3f}"); print(verdict(tr, base[src]))
    R = {"state: coin+btc 4h trend": SIMPLE["+ btc 4h trend"], "state: coin+btc 4h trend, btc 1d move < 0": SIMPLE["coin+btc 4h trend, btc 1d move < 0"],
         "state: 4 trends, btc 1d move < 0": SIMPLE["+ btc 1d move < 0"], "state: 7d and 30d momentum > 0.5": SLOW["7d and 30d momentum > 0.5"],
         "5d breakout, coin+btc 4h trend": SIMPLE["coin+btc 4h trend, 5d breakout"], "20d breakout": BREAKOUT["20d breakout"]}
    for nm, f in R.items():
        test(f"1h {nm}, 4h exits", lambda s: rule_entries(s, "1h", f), base["4h"], rule=nm)
