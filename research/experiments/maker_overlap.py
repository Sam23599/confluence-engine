"""Slices of saved trades, no new rules. (a) Are the hot-market bids the fast fall under another name? They are split by the daily trend
and by whether the fast-fall signal was on in the last hour. (b) Does the fast fall itself live in hot markets? Split by 1h ATR as % of price.
Needs maker_fastfall.py and maker_hot.py to have run."""
from maker_sim import *
from maker_fastfall import signal

q = lambda t: f"{t.net.mean():+.3f} R, n {len(t):5d}, win {100 * (t.net > 0).mean():.0f}%, weeks {(t.t // lab.WEEK).nunique():3d}, without best 5 weeks {less_best(t):+.3f}" if len(t) > 20 else f"n {len(t)}"


def job(sym):
    b = coin(sym, "5m"); s = signal(b); near = pd.Series(s).rolling(12, min_periods=1).max().to_numpy() > 0
    return pd.DataFrame(dict(sym=sym, i=np.arange(len(s)), day=b["day"], ff=near, atr_pct=100 * b["U"] / b["c"]))


if __name__ == "__main__":
    P = {}
    for sym in lab.MAJORS: P[sym] = job(sym).set_index("i")
    tag = lambda t: pd.concat([g.assign(**{k: P[s][k].reindex(g.i).to_numpy() for k in ("day", "ff", "atr_pct")}) for s, g in t.groupby("sym")])
    hot, ff = pd.read_pickle(f"{OUT}/hot.pkl"), pd.read_pickle(f"{OUT}/fastfall.pkl")
    for nm in ("hot bid base", "hot bid lim0.03", "hot fall 1.0U market"):
        t = tag(hot[nm][0][lambda x: x.why != "END"]); print("\n" + nm)
        for lab_, m in (("daily up", t.day == 1), ("daily mixed", t.day == 0), ("daily down", t.day == -1), ("fast-fall signal on", t.ff), ("fast-fall signal off", ~t.ff.astype(bool)), ("daily up, fast fall off", (t.day == 1) & ~t.ff.astype(bool))):
            print(f"   {lab_:26s}", q(t[m]))
        print("   by coin", t.groupby("sym").net.agg(["mean", "size"]).round(3).T.to_dict("list"))
        y = pd.to_datetime(t.t, unit="ms").dt.year; print("   by year", {int(k): (round(g.net.mean(), 3), len(g)) for k, g in t.groupby(y)})
        t["band"] = pd.cut(t.atr_pct, [0, 2.5, 3, 4, 5, 99]); print("   by ATR %", {str(k): (round(g.net.mean(), 3), len(g)) for k, g in t.groupby("band", observed=True)})
    t = tag(ff["5m ff market entry"][0]); t["band"] = pd.cut(t.atr_pct, [0, 1, 1.5, 2, 3, 99]); print("\nfast fall at market, by 1h ATR as % of price")
    for k, g in t.groupby("band", observed=True): print(f"   {str(k):12s}", q(g))
