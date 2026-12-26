"""Session breakouts on gold, silver and oil: orders around fixed clock times. Step 1: the order builder and a coarse look.

Written on 26 December 2026. Expected before the first run:
1. London open (minute 600). Asia is quiet, London brings the first large volume. A break of the Asian range should go on into the New York
   morning, more so after a narrow Asian range.
2. Pit opens (gold and silver 920, oil 960). The first 15 to 60 minutes collect the orders of the night and the US figures of 08:30. A break of
   that opening range should go on until the pit closes. Published for crude oil, mostly in volatile years.
3. US stocks (990) and, for oil, the weekly stock report (Wednesday, 1050). New information needs time, so a break of the range before it should go on.
4. Yesterday's high and low, and those of the last 5 and 20 days. Many orders rest there. Breaks with the daily trend should go on, breaks against it fail.
5. Size of the range. After a narrow one the day still has room, after a wide one the move is done.
If none of these shows up before costs on several markets and in both halves of 2009 to 2018, the family is empty.

Came out: before costs nearly every break goes on, but mostly by only 0.01 to 0.06% of the price; costs are 0.04 to 0.07%. With the stop at the other side the ranges of today
lose 0.04 to 0.19 R. Only the levels of whole days (yesterday, 5 and 20 days) end around or just above zero, with -0.01 to +0.02 R.

A person in India can act from about minute 330 to 1230 in summer and winter alike (minute m is 02:30 + m there in summer, 03:30 + m in winter).
Ends of trades after 1230 are only used to measure, not as a rule. Both orders of a day stay in the market: nobody is there to cancel the second one.

    python -m experiments.metals_sessions            the coarse look"""
import functools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, metals_lab as M

M.load = functools.lru_cache(None)(M.load)                     # the candles are read once per run
HALF = int(pd.Timestamp("2014-01-01").timestamp() * 1000)
TAG = "sessions: "                                             # in front of every name in the registry, so that this family can be counted


def pit(b): return 920 if b["sym"].startswith("XA") else 960


def days(b, n=20):
    """One row per trading day: number, high, low, close, and the mean true range of the n days BEFORE it."""
    d, f = np.unique(b["day"], return_index=True); h, l = np.maximum.reduceat(b["h"], f), np.minimum.reduceat(b["l"], f); c = b["c"][np.append(f[1:], len(b["c"])) - 1]
    p = np.append(np.nan, c[:-1]); tr = np.fmax(h, p) - np.fmin(l, p)
    return d, h, l, c, lab.shift(lab.sma(tr, n), 1)


def at(b, day, minute): return np.searchsorted(b["t"], day * M.DAY + np.asarray(minute) * 60_000)       # first candle at or after this time


def span(b, i0, i1):
    """High and low of the candles i0 to i1 - 1."""
    k = np.c_[i0, np.maximum(i1, i0 + 1)].ravel(); end = [np.nan] * 2; return np.maximum.reduceat(np.append(b["h"], end), k)[::2], np.minimum.reduceat(np.append(b["l"], end), k)[::2]


def orders(b, a=60, z=600, start=None, last=840, out=1200, prev=0, stop=("range", 1.), tp=None, side="both", trend=0, width=None, dow=None, buf=0., delay=0, floor=0., quiet=None, narrowest=0, hours=0, norm=20, broken="market", quiet24=None):
    """Two stop orders a day: buy above the high and sell below the low of a range.
    a, z    minutes between which the range is measured ("pit" + n: counted from the opening of the pit). prev = n: high and low of the n days before instead;
            hours = n: high and low of the last n trading hours before `start` instead
    start   minute from which the orders work (z if empty), last = minute at which unfilled ones are cancelled, out = end of the trade (from 1440 on: next trading day)
    stop    ("range", k) = k times the range away from the order, ("atr", k) = k times the mean daily range of 20 days; never closer than `floor` daily ranges
    tp      target as a multiple of the risk. side: both, long, short, with or against the trend = yesterday's close above or below that of `trend` days before;
            trend = "4h": the price at the start above or below its average of the last 120 trading hours, i.e. of 30 four-hour candles ("240h": of 240 hours)
    width   (from, to) size of the range in daily ranges. dow = weekdays, 0 = Monday. buf = distance of the order from the range in daily ranges
    quiet   (n, x): only after n days whose ranges were on average below x daily ranges. narrowest = n: only if yesterday's range was the smallest of the last n days
    quiet24 like quiet for one day, but measured over the last 24 trading hours before `start` instead of the last calendar day
    delay   candles by which the person is late; the range stays the same. norm = days behind a "normal day"
    broken  what happens when the price is beyond the level already when the order is placed: "market" = in at once, "skip" = no order
    Columns for later questions, all known at yesterday's close: vol = daily range in % of the price, yday = yesterday's range in daily ranges,
    far = way from the price at the start to the order in daily ranges, t1, t5, t20, t60 = 1 if the order goes with the move of the last 1, 5, 20, 60 days and -1 if against it."""
    m = lambda x: pit(b) + int(x[3:] or 0) if isinstance(x, str) else x
    a, z, last, out = m(a), m(z), m(last), m(out); start = z if start is None else m(start)
    d, H, L, C, A = days(b, norm); i0, i1, i = at(b, d, a), at(b, d, z), at(b, d, start)
    ok = np.isfinite(A) & (i < len(b["t"])); ok[ok] = b["t"][i[ok]] <= (d[ok] * M.DAY + (start + 10) * 60_000)                                        # the market is open at the start
    if prev: hi, lo = lab.shift(lab.highest(H, prev), 1), lab.shift(lab.lowest(L, prev), 1)
    elif hours: ok &= i >= hours * 12; hi, lo = span(b, np.maximum(i - hours * 12, 0), i)
    else: hi, lo = span(b, i0, i1); ok &= i1 - i0 >= .6 * (z - a) / 5
    w = (hi - lo) / A; ok &= np.isfinite(w) & (w > 0)
    if width: ok &= (w >= width[0]) & (w < width[1])
    if quiet: ok &= np.nan_to_num(lab.shift(lab.sma(H - L, quiet[0]), 1) / A, nan=9.) < quiet[1]
    if quiet24: x, y = span(b, np.maximum(i - 288, 0), i); ok &= (i >= 288) & (np.nan_to_num((x - y) / A, nan=9.) < quiet24)
    if narrowest: ok &= lab.shift(H - L, 1) <= lab.shift(lab.lowest(H - L, narrowest), 1)
    if dow is not None: ok &= np.isin((d + 3) % 7, dow)
    if isinstance(trend, str): q = np.clip(i - 1, 0, None); e = np.nan_to_num(np.sign(b["c"][q] - lab.sma(b["c"], 12 * (120 if trend == "4h" else int(trend[:-1])))[q]))
    else: e = np.sign(lab.shift(C, 1) - lab.shift(C, 1 + trend)) if trend else np.zeros(len(d))
    c1 = lab.shift(C, 1); info = dict(vol=A / c1 * 100, yday=lab.shift((H - L), 1) / A, t1=np.sign(c1 - lab.shift(C, 2)), t5=np.sign(c1 - lab.shift(C, 6)), t20=np.sign(c1 - lab.shift(C, 21)), t60=np.sign(c1 - lab.shift(C, 61)))
    end = at(b, d, out) if out < 1440 else np.append(at(b, d[1:], out - 1440), len(b["t"]))
    r = np.maximum((hi - lo) * stop[1] if stop[0] == "range" else A * stop[1], floor * A); rows = []
    for s in (1, -1):
        if (side == "long" and s < 0) or (side == "short" and s > 0): continue
        k = ok & ((e == s) if side == "with" else (e == -s) if side == "against" else True); x = (hi if s > 0 else lo) + s * buf * A
        late = (b["c"][np.clip(i + delay - 1, 0, len(b["c"]) - 1)] - x) * s >= 0; k = k & ~late if broken == "skip" else k
        rows.append(pd.DataFrame(dict(i=i + delay, dir=s, kind=1, late=late, far=(x - b["c"][np.clip(i + delay - 1, 0, len(b["c"]) - 1)]) * s / A, px=x, sl=x - s * r, tp=x + s * r * tp if tp else np.nan, last=at(b, d, last) - 1, out=end, w=w, **{n: v * s if n[0] == "t" else v for n, v in info.items()}))[k])
    q = pd.concat(rows, ignore_index=True); return q[(q["last"] >= q.i) & (q.out > q["last"])].sort_values("i", kind="stable").reset_index(drop=True)


def look(name, markets=M.MARKETS, fn=orders, show=True, **kw):
    """One variant through the test bench, plus a line with the result before costs per market and half (to 2013 / from 2014) in R and the move in % of the price."""
    t = M.run(fn, markets=markets, name=TAG + name, **kw)
    if show and len(t):
        a = t.t < HALF; f = lambda x: f"{x.gross.mean():+.2f}" if len(x) > 4 else "  . "; mv = (t.exit - t.entry) * t.dir / t.entry * 100
        print("      before costs " + "   ".join(f"{s[:3]} {f(t[(t.sym == s) & a])}/{f(t[(t.sym == s) & ~a])} R {mv[t.sym == s].mean():+.3f}% (cost {M.COST[s]:.2f})" for s in markets), flush=True)
    return t


RANGES = {"Asia 60-600": dict(a=60, z=600, last=840), "London 30 min": dict(a=600, z=630, last=840), "London 60 min": dict(a=600, z=660, last=840),
          "pit 15 min": dict(a="pit", z="pit15", last=1140), "pit 30 min": dict(a="pit", z="pit30", last=1140), "pit 60 min": dict(a="pit", z="pit60", last=1140),
          "stocks 15 min": dict(a=990, z=1005, last=1140), "stocks 30 min": dict(a=990, z=1020, last=1140), "stocks 60 min": dict(a=990, z=1050, last=1140),
          "day so far at the pit open": dict(a=60, z="pit", last=1140), "yesterday, from London": dict(prev=1, start=600, last=1140),
          "5 days, from London": dict(prev=5, start=600, last=1140), "20 days, from London": dict(prev=20, start=600, last=1140)}


if __name__ == "__main__":
    print("Size of the ranges and what the costs are in R with the stop at the other side (median, and the narrowest tenth)")
    for n, k in RANGES.items():
        line = []
        for s in M.MARKETS:
            b = M.load(s); q = orders(b, **k); r = (q.px - q.sl).abs() / q.px * 100; line.append(f"{s[:3]} {q.w.median():.2f} days, stop {r.median():.2f}%, cost {M.COST[s] / r.median():.2f} ({M.COST[s] / r.quantile(.1):.2f}) R")
        print(f"  {n:28s}" + " | ".join(line))
    for out in (1200, 1380):
        for sn, st in (("stop other side", ("range", 1.)), ("stop 1 day range", ("atr", 1.))):
            print(f"\n--- out at {out}, {sn}")
            for n, k in RANGES.items():
                if "days, from" in n and st[0] == "range": continue                                    # a stop several days wide says nothing within a day
                look(f"{n}, {sn}, out {out}", **{**k, "out": out, "stop": st})
            look(f"oil report Wed 990-1050, {sn}, out {out}", markets=["WTIUSD", "BCOUSD"], a=990, z=1050, last=1170, out=out, stop=st, dow=(2,))
