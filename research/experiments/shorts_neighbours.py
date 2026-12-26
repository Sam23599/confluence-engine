"""Shorts study, part 4: is the fast-fall cover a plateau, how many events carry it, and what separates good shorts from bad?

    python shorts_neighbours.py

1. Cover at the next open after the 4-hour fall reaches k daily ATRs, k = 1.0, 1.5, 2.0 (0.8 and 1.25 are in shorts_exits.py),
   and the opposite case: cover after a 4-hour RISE of 0.8 daily ATRs. All four rules.
2. The trades that the 1.25 cover really changed: how many, in how many weeks, and what each week added.
3. The shorts of all four rules, normal exits, in five equal groups of one reading at a time (nothing is tuned here, but it is
   a look at seven readings and is reported as such).
"""
from shorts_core import *
from shorts_exits import FALL, table

RISE = lambda k: (lambda R: np.nan_to_num(R["fall4"]) <= -k)
PLANS = {**{f"cover after a 4h fall of {k} daily ATR": dict(cover=FALL(k)) for k in (1.0, 1.5, 2.0)},
         "cover after a 4h rise of 0.8 daily ATR": dict(cover=RISE(0.8))}

if __name__ == "__main__":
    B = Bench()
    table(B, "short", PLANS)

    print("\nwhat the 1.25 cover changed (same signals, each traded on its own, so pairs match exactly)")
    for n in RULES:
        sig = B.signals(n, "short"); a = B.run(sig, n, "short");
        # the trades that were taken with normal exits, traded again with the cover
        own = {s: g[["i", "dir", "sl"]] for s, g in a.groupby("sym")}
        z = B.run(own, n, "short", cover=FALL(1.25), keep_all=True).merge(a, on=["sym", "i"], suffixes=("", "_0"))
        z = z[(z.why != "END") & (z.why_0 != "END")]; z["gain"] = z.net - z.net_0
        ch = z[z.gain.abs() > 1e-9]; w = ch.groupby(ch.t // lab.WEEK).gain.sum().sort_values()
        print(f"  {n:9s} {len(ch):3d} of {len(z)} trades changed, in {len(w)} weeks; mean change {ch.gain.mean():+.2f}R, better in {100 * (ch.gain > 0).mean():.0f}%; "
              f"total {ch.gain.sum():+.1f}R, best week {w.iloc[-1]:+.1f}R, without best 3 weeks {w.iloc[:-3].sum():+.1f}R, worst week {w.iloc[0]:+.1f}R")

    rows = []
    for n in RULES:
        t = closed(B.run(B.signals(n, "short"), n, "short"))
        for s, g in t.groupby("sym"):
            b, R = B.B[s], B.R[s]; k = g.i.to_numpy(); x = lab.htf_pine(b, "1d")
            d50 = lab.up((x["c"] - lab.ema(x["c"], 50)) / lab.atr(x["h"], x["l"], x["c"]), x["map"])
            rows.append(pd.DataFrame(dict(net=g.net.to_numpy(), t=g.t.to_numpy(), rule=n, ext50=d50[k], place30=R["p30"][k], fall24=R["fall24"][k], fall4=R["fall4"][k],
                                          day_atr_pct=100 * R["DA"][k] / b["c"][k], rs30=100 * R["rs30"][k], rs7=100 * R["rs7"][k])))
    Z = pd.concat(rows); print(f"\nshorts of all four rules ({len(Z)}), net R by fifths of a reading, low to high (limits) and rank correlation with its week-clustered t")
    for c in ("ext50", "place30", "fall24", "fall4", "day_atr_pct", "rs30", "rs7"):
        q = Z.dropna(subset=[c]); g = pd.qcut(q[c], 5); m = q.groupby(g, observed=True).net.mean()
        x, y = q[c].rank().to_numpy(), q.net.clip(upper=8).rank().to_numpy(); x, y = (x - x.mean()) / x.std(), (y - y.mean()) / y.std()
        _, v = np.unique(q.t // lab.WEEK, return_inverse=True); r = (x * y).mean(); se = np.sqrt((np.bincount(v, x * y - r * x * x) ** 2).sum()) / len(q)
        print(f"  {c:12s} " + "  ".join(f"{v_:+.2f} (<{iv.right:.2f})" for iv, v_ in m.items()) + f"   corr {r:+.3f} (t {r / se:+.1f})"
              f"   halves " + " / ".join(f"{np.corrcoef(h[c].rank(), h.net.clip(upper=8).rank())[0, 1]:+.3f}" for h in (q[q.t < CUT], q[q.t >= CUT])))
