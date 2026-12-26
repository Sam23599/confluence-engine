"""Breadth 11: final numbers of variants that were already counted (nothing new is tried here).
1. The company rule written again from its description, the way a chart script would see it: every value is read on the chart's own candles, the
   reference coins through their close on the same candle, daily values from the last closed day. Must give the same trades as the tables.
2. Results by coin, with higher costs, and the fall at entry of first buys and of buys right after a stop."""
from breadth_lib import *
from breadth_8_company import add_company, REFS
from candidates import ind, atr1h, daily_up


def company_rule(sym, tf, k=1.0, need=1, level=1.0, stop=1.5, hold_h=4, look_h=4):
    """Signals of one chart. Order of checks: daily trend, own fall, company."""
    b = lab.bars(sym, tf); c, st = b["c"], b["step"]; n, m = look_h * 3_600_000 // st, hold_h * 3_600_000 // st
    atr_d = lambda x: lab.atr(x["h"], x["l"], x["c"])                                   # ATR14 of daily candles
    own = (lab.shift(c, n) - c) / ind(b, "1d", atr_d)
    count = np.zeros(len(c))
    for s in (x for x in REFS if x != sym):
        r = lab.bars(s, tf); j = np.searchsorted(r["t"], b["t"]); j = np.clip(j, 0, len(r["t"]) - 1); same = r["t"][j] == b["t"]
        rc = np.where(same, r["c"][j], np.nan); rd = ind(r, "1d", atr_d)[j]              # reference close and daily ATR on the chart's candles
        f = (lab.shift(rc, n) - rc) / rd; f[~np.isfinite(f)] = -9
        count += pd.Series(f).rolling(n, min_periods=1).max().values >= level           # fell enough at any time in the last look_h hours
    U = atr1h(b); i = np.flatnonzero((ind(b, "1d", daily_up) == 1) & (own >= k) & (count >= need) & np.isfinite(U))
    i = i[(i >= lab.WARMUP[tf]) & (b["t"][i] >= lab.START)]
    return lab.one_at_a_time(lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=c[i] - stop * U[i])), lab.Exits(0, 0, 0, max_bars=m), U))


def costs(t): return " ".join(f"{100 * c:.2f}%: {(t.gross - c * t.entry / t.risk).mean():+.3f}" for c in (.0014, .0025, .004))


if __name__ == "__main__":
    print("1. written again from the description (table -> chart style)")
    for tf in ("5m", "15m"):
        d = add_company(load(tf=tf), tf); up = d["T"] == 1
        for k in ((1.0, 1.25) if tf == "5m" else (1.0,)):
            a = ok(lab.one_at_a_time(d[up & (d.f4 >= k) & (d.q100 >= 1)])); b = pd.concat([company_rule(s, tf, k) for s in lab.MAJORS]); b = ok(b)
            same = len(set(zip(a.sym, a.i)) & set(zip(b.sym, b.i))); print(f"   {tf} k {k}: tables n {len(a)} net {a.net.mean():+.4f} | chart style n {len(b)} net {b.net.mean():+.4f} | same trades {same}")
            print("      costs:", costs(b), f"| stop {100 * b.riskpct.median():.1f}% away (median), stopped {100 * (b.why == 'SL').mean():.0f}%, average win {b.net[b.net > 0].mean():+.2f} R, average loss {b.net[b.net <= 0].mean():+.2f} R")
            print("      by coin:", " ".join(f"{s[:-4]} {x.net.mean():+.2f}({len(x)})" for s, x in b.groupby("sym")))
        if tf == "5m": D = d
    d = D; up = d["T"] == 1; t = ok(lab.one_at_a_time(d[up & (d.f4 >= 1)])).sort_values(["sym", "t_in"]).copy()
    print("\n2. plain rule, costs:", " ".join(f"{100 * c:.2f}%: {(t.gross - (c / lab.COST) * (t.gross - t.net)).mean():+.3f}" for c in (.0014, .0025, .004)))
    again = (t.groupby("sym").why.shift() == "SL") & (t.t_in - t.groupby("sym").t_out.shift() <= 4 * 3_600_000)
    for nm, x in (("first buys", t[~again]), ("right after a stop", t[again])):
        print(f"   {nm:20s} n {len(x)} own fall at entry {x.f4.median():.2f} ATR, others in company {x.r100.mean():.1f} of 9, net {x.net.mean():+.3f}, alone {x[x.q100 == 0].net.mean():+.2f} ({(x.q100 == 0).sum()}), in company {x[x.q100 > 0].net.mean():+.2f} ({(x.q100 > 0).sum()})")
    y, k = matched(d, int(again.sum()), name="as many as buys after a stop", quiet=True); print(f"   plain rule with k {k:.2f}: {ok(y).net.mean():+.3f} R on {len(y)} trades"); versus(t[again], y, "buys after a stop over the plain rule at the same count")
