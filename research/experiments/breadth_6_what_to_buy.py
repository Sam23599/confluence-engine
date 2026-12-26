"""Breadth 6: when the market flushes, what should be bought? A flush is the first candle on which the average 4h fall of Bitcoin and Ethereum
reaches 0.8 of their daily ATRs while Bitcoin's daily trend is up; no new flush for the next 4 hours. At that same moment every coin could be
bought with the usual exits (stop 1.5 x 1h ATR, out after 4 hours). Baskets are compared on the same flushes. Second definition as a check:
at least 60% of the coins have fallen 0.75 daily ATR."""
from breadth_lib import *


def flushes(d, m):
    """First candle of each flush: times at which m is true, at least 4 hours apart."""
    t = np.sort(d.loc[m, "t"].unique()); keep, last = [], -10 ** 15
    for x in t:
        if x >= last + 4 * 3_600_000 + 300_000: keep.append(x); last = x
    return d[d.t.isin(keep)].copy()


def top(e, col, n, asc=False):
    return e.sort_values(["t", col], ascending=[True, asc]).groupby("t").head(n).index


if __name__ == "__main__":
    d = load(); d = d[d.filled]; d["mkt"] = (d.B_f4 + d.E_f4) / 2; d["fpct"] = d.f4 * d.dp
    for tag, m, full in (("BTC+ETH fell .8", (d.mkt >= .8) & (d.B_T == 1), True), ("60% of coins fell .75", (d.share >= .6) & (d.B_T == 1), False)):
        e = flushes(d, m); u = e[e["T"] == 1]; N = e.t.nunique()
        print(f"\n{tag}: {N} flushes in 5 years, coins in an uptrend at a flush: {len(u) / N:.1f} of {len(e) / N:.1f}")
        B = {"Bitcoin": e.index[e.sym == "BTCUSDT"], "Ethereum": e.index[e.sym == "ETHUSDT"], "every coin in an uptrend": u.index,
             "the one that fell most (daily ATRs)": top(u, "f4", 1), "the three that fell most (daily ATRs)": top(u, "f4", 3)}
        if full:
            B.update({"the three that fell least": top(u, "f4", 3, True), "the three that fell most in %": top(u, "fpct", 3),
                      "the three that fell most beyond beta": top(u, "res4", 3), "every coin NOT in an uptrend": e.index[e["T"] < 1]})
        R = {}
        for nm, ix in B.items():
            t = R[nm] = take(e, e.index.isin(ix), f"5m flush {tag}: buy {nm}", dict(flush=tag, basket=nm), quiet=True); z = lab.summary(t)
            pct = 100 * t.net * t.riskpct; g = pct.groupby(t.t).mean()
            print(f"  {nm:40s} n {z['n']:5d} win {z['win']:.0f}% gross {z['gross']:+.3f} net {z['net']:+.3f} R [{z['lo']:+.2f},{z['hi']:+.2f}] t {z['t']:+.1f} | {pct.mean():+.2f}% of price per trade, worst flush {g.min():+.1f}% | mean fall {t.f4.mean():.2f} ATR | {detail(t)[:60]}")
        for a, b in (("the three that fell most (daily ATRs)", "Bitcoin"), ("the three that fell most (daily ATRs)", "Ethereum"), ("the three that fell most (daily ATRs)", "every coin in an uptrend")):
            versus(R[a], R[b], f"{a} over {b}")
