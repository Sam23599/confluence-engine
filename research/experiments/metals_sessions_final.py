"""Session breakouts on gold, silver and oil: what was asked, what came out, and the one finalist.

Written on 26 December 2026. Only the candles of 2009 to 2018 were used (gold and silver from spring 2009, oil from November 2010). Nothing here says how the rule does later.

Asked: do orders at fixed clock times pay on 5-minute candles? Covered: breaks of the Asian range at the London open, of the first 15 to 60 minutes of London, of the pits and
of US stocks, of the hour before the weekly oil report, of the highs and lows of the last 1 to 20 days and 12 to 120 trading hours, and moves of a fixed size away from the
price at a fixed time. Both directions, or only with or against a trend (1, 5, 20 and 60 days, 24 to 480 hours); narrow and wide ranges; quiet and wide days before; weekdays;
stops at the other side of the range, at half of it or 0.2 to 1 normal days away; ends between minute 960 and the next evening; targets of 1 to 4 times the risk.

Came out:
1. Before costs nearly every break goes on, on all four markets, but ranges of today mostly by 0.01 to 0.06% of the price and levels of 5 and 20 days by 0.03 to 0.14%. The costs
   are 0.04 to 0.07%.
2. Ranges of today lose after costs: Asia -0.05 R, first hour of London -0.08, first hour of the pits and of US stocks -0.06, the shorter ones -0.10 to -0.19, oil report -0.15.
3. Breaks get better step by step, in both halves of the years, when the day before was quiet, when the level is several days old, and when the orders are in before London opens.
4. The finalist joins the three. Days end at 17:00 in New York. Morning look (minute 330, 08:00 in India in summer, 09:00 in winter): if yesterday's range was below 0.8 of a
   normal day (mean true range of 20 days), place a buy stop just below the high and a sell stop just above the low of the last 10 days, 0.05 normal days inside, each with a
   stop loss half a normal day away. Evening look (minute 1200, 22:30 or 23:30): cancel what was not filled, close what is open. No target.
   Gold and silver: 559 trades, about one a week, +0.161 R after costs, t 3.6, nine of ten years above zero, every neighbouring setting too; random direction -0.048 R.
   The 0.05 inside came last, after the test of the fills and on gold and silver only. Orders exactly at the level: 523 trades, +0.149 R, t 3.1, ten of ten years.
   Oil, judged second because its candles jump when the contract changes: +0.065 R as it is, +0.076 R with the jumps removed (t 1.7). It agrees, but proves nothing alone.
5. Against it: more than half of the profit comes from gold shorts (gold longs +0.05 R).
   Placing the orders one candle later changes nothing (+0.161 R). But the price runs away when the level breaks, so the fill matters: 0.02% worse leaves +0.13 R, 0.05% worse
   +0.09 R (t 2.0), entry at the open of the candle after the break +0.10 R (t 2.4). Twice the costs leave +0.10 R (t 2.2).
   With levels from the last 240 trading hours instead of ten days gold stays at +0.20 R, silver falls from +0.13 to +0.05 R (both +0.126 R, t 2.9).
6. Just missed: the break of the Asian range from 600 to 840 with the 4-hour trend after a quiet day, stop 0.3 normal days. Gold and silver +0.163 R, but t 2.9, almost all of it
   from gold, and with fills 0.05% worse only +0.02 R.

Variants: 1,406 different trade tables, parts of others included (1,738 lines "sessions: " in the registry, some repeated), most of them on the way to this rule or around it. The
best of so many without any edge has a t of about 3.3, so the 3.6 alone proves little. What speaks for the rule: both halves, all neighbours, and metals_sessions_luck.py, which
repeats 30 rules of this kind (not the whole search) on invented prices. Whole days turned over by lot, moves within the day kept: best t below 3.1 in 95% of 200 cases, highest 3.8,
as good as the real prices in 1%, the rule itself never. Every candle by lot: below 1.6 in 95%, highest 2.5. With settings chosen on one half of the years, the other half stayed
above zero (metals_sessions_robust.py).

    python -m experiments.metals_sessions_final"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, metals_lab as M

METALS = ["XAUUSD", "XAGUSD"]


def quiet_break(b, days=10, quiet=.8, inside=.05, stop=.5, start=330, end=1200, normal=20):
    """The orders of every trading day that follows a quiet one.
    A normal day is the mean true range of the last `normal` finished days. Quiet: yesterday's high minus low was below `quiet` normal days.
    At minute `start` a buy stop `inside` normal days below the highest high and a sell stop as far above the lowest low of the last `days` finished days, each with a stop
    loss `stop` normal days from the order. A side whose order price is already behind the market gets none. At minute `end` open orders are cancelled and open trades closed.
    Both sides may be filled on one day."""
    t = b["t"]; d, f = np.unique(b["day"], return_index=True); H, L, C = np.maximum.reduceat(b["h"], f), np.minimum.reduceat(b["l"], f), b["c"][np.append(f[1:], len(t)) - 1]
    known = lambda x: lab.shift(x, 1)                                                                     # what a finished day leaves for the next one
    p = known(C); size = known(lab.sma(np.fmax(H, p) - np.fmin(L, p), normal)); buy, sell = known(lab.highest(H, days)) - inside * size, known(lab.lowest(L, days)) + inside * size
    at = lambda minute: np.searchsorted(t, d * M.DAY + minute * 60_000); i, j = at(start), at(end); price = b["c"][np.maximum(i, 1) - 1]          # last price before the look
    go = (known(H - L) < quiet * size) & (i < j) & (t[np.minimum(i, len(t) - 1)] <= d * M.DAY + (start + 10) * 60_000)                          # quiet day before, market open now
    side = lambda s, x: pd.DataFrame(dict(i=i, dir=s, kind=1, px=x, sl=x - s * stop * size, last=j - 1, out=j))[go & ((x - price) * s > 0)]
    return pd.concat([side(1, buy), side(-1, sell)]).sort_values("i", kind="stable").reset_index(drop=True)


FINALISTS = {"10-day break after a quiet day": dict(fn=quiet_break, kw=dict(days=10, quiet=.8, inside=.05, stop=.5, start=330, end=1200), markets=METALS, tf="5m")}
NEIGHBOURS = dict(days=(5, 7, 8, 12, 15, 20), quiet=(.6, .7, .9, 1.), inside=(-.05, 0., .02, .1, .15), stop=(.3, .4, .6, .75), start=(240, 300, 335, 360, 420, 510, 600), end=(1080, 1140, 1170, 1230, 1260, 1320), normal=(10, 15, 30, 40))


if __name__ == "__main__":
    from experiments.metals_sessions import TAG
    from experiments.metals_sessions_fills import late, worse
    from experiments.metals_sessions_filters import part
    from experiments.metals_sessions_maps import cell
    from experiments.metals_sessions_oil import OILS, adjusted, clean
    for name, x in FINALISTS.items():
        fn, kw, mk = x["fn"], x["kw"], x["markets"]; t = M.run(fn, markets=mk, name=TAG + name, **kw); M.coin_flip(fn, markets=mk, **kw); y = pd.to_datetime(t.t, unit="ms").dt.year
        print("   by year: " + "  ".join(f"{k} {v.mean():+.2f} ({len(v)})" for k, v in t.net.groupby(y))); print()
        for n, q in (("long", t.dir > 0), ("short", t.dir < 0), *((f"{s[:3]} {w}", (t.sym == s) & (t.dir == v)) for s in mk for w, v in (("long", 1), ("short", -1))), ("to 2013", y < 2014), ("from 2014", y > 2013)): part(f"{name}, {n}", t, q)
        for f in (1.5, 2.): part(f"{name}, costs x {f}", t.assign(net=t.gross - f * t.sym.map(M.COST) / t.risk), slice(None))
        for w in (.02, .05): part(f"{name}, filled {w}% worse at entry and stop", worse(t, w), slice(None))
        part(f"{name}, in one candle after the break", late(t), slice(None))
        print("\n   neighbours, one setting changed at a time: average after costs, t, trades, before costs to 2013 / from 2014")
        for k, vs in NEIGHBOURS.items():
            for v in vs: print(f"   {k:7s}{v:<6} {cell(f'{name}, {k} {v}', fn, mk, **{**kw, k: v})}", flush=True)
        print("\n   the same rule on oil, whose candles change the contract without adjustment"); raw = pd.concat([M.simulate(M.load(o), fn(M.load(o), **kw)) for o in OILS], ignore_index=True); c = clean(raw, kw["days"])
        part(f"{name}, oil as it is", raw, slice(None)); part(f"{name}, oil, no change near", raw, c); part(f"{name}, oil, jumps removed", pd.concat([M.simulate(adjusted(o), fn(adjusted(o), **kw)) for o in OILS], ignore_index=True), slice(None))
        print(); M.run(fn, name=TAG + name + ", all four markets", **kw); M.coin_flip(fn, **kw)
