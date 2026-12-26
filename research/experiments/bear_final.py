"""Bear family, final. The only idea that worked: the known fast-fall buy also pays in a mixed daily market, where it was silent.
The numbers here are for the ADDED trades only, those outside the full daily uptrend. The split by the 200-day average was brought in
after steps 1 and 2 had shown the mixed market to be uneven, so it is less independent evidence than the plain mixed regime.

Rule (long only), read at the close of a chart candle and filled at the next open:
  1. Last daily candle that closed before this chart candle opened: C, EMA20, EMA50, EMA200, ATR14 = D.
     full uptrend = C > EMA50, C > EMA200 and EMA20 > EMA50; full downtrend = all three reversed; mixed = anything else.
     where = "mixed"        mixed market
             "mixed above"  mixed market with C > EMA200
             "above"        C > EMA200 alone (full uptrend plus "mixed above"): the one-line filter for a script
             "below"        C <= EMA200 (full downtrend plus the rest of mixed): rejected
  2. close[4 hours ago] - close >= K x D. 48 candles back on 5m, 16 on 15m.
  3. No open position in this coin on this chart.
  Stop: signal close - 1.5 x ATR14 of the last 1h candle closed before this chart candle opened. Out at the close of the candle 4 hours
  after the entry candle. No target, no trailing.

    python bear_final.py          rows already in the registry are printed again but not logged twice
"""
import json
from bear_core import *
import evaluate
from candidates import ind, atr1h, frame, fast_fall


def fall_buy(b, btc, k=1.25, where="mixed", stop=1.5, hold_h=4, look_h=4):
    c, per = b["c"], H / b["step"]
    def side(x): r = (x["c"] > lab.ema(x["c"], 200)).astype(float); r[:200] = np.nan; return r
    A, T = ind(b, "1d", side), ind(b, "1d", daily_up)
    D, U = ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), atr1h(b)
    ok = {"mixed": T == 0, "mixed above": (T == 0) & (A == 1), "above": A == 1, "below": A == 0}[where]
    i = np.flatnonzero(ok & (lab.shift(c, int(look_h * per)) - c >= k * D) & np.isfinite(U))
    return frame(i, np.ones(len(i), int), c, stop * U), lab.Exits(0, 0, 0, max_bars=int(hold_h * per)), U


def rebuild(j):
    """The rule in plain loops from raw candles, without lab.simulate, the regime function or the higher-timeframe helper."""
    sym, tf, k, where = j
    a = lab.bars(sym, tf); t, o, h, l, c = (a[x] for x in "tohlc"); n = 14_400_000 // a["step"]
    def candles(ms):
        g = pd.DataFrame(dict(k=t // ms, h=h, l=l, c=c)).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        return (g.index.to_numpy() + 1) * ms, g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()
    def smooth(x, w):
        y, out = x[0], []
        for q in x: y += w * (q - y); out.append(y)
        return np.array(out)
    def atr14(hh, ll, cc):
        pc = np.append(cc[0], cc[:-1]); tr = np.maximum(hh, pc) - np.minimum(ll, pc); tr[0] = hh[0] - ll[0]; return smooth(tr, 1 / 14)
    hT, *q = candles(3_600_000); dT, dH, dL, dC = candles(86_400_000)
    A1, AD, e20, e50, e200 = atr14(*q), atr14(dH, dL, dC), smooth(dC, 2 / 21), smooth(dC, 2 / 51), smooth(dC, 2 / 201)
    out, i = [], max(lab.WARMUP[tf], int(np.searchsorted(t, lab.START)))
    while i < len(c) - 2 and t[i] < END:
        d, m = np.searchsorted(dT, t[i], "right") - 1, np.searchsorted(hT, t[i], "right") - 1
        s = [dC[d] > e50[d], dC[d] > e200[d], e20[d] > e50[d]]; full = all(s) or not any(s)
        fit = {"mixed": not full, "mixed above": s[1] and not full, "above": s[1], "below": not s[1]}[where]
        if d >= 200 and fit and c[i - n] - c[i] >= k * AD[d]:
            sl, e, x, j = c[i] - 1.5 * A1[m], o[i + 1], None, i + 1
            if e > sl:
                while j < len(c):
                    if l[j] <= sl: x = min(sl, o[j]) if j > i + 1 else sl; break
                    if j - i - 1 == n: x = c[j]; break
                    j += 1
                if x is None: break
                out.append((i, (x - e) / (c[i] - sl) - .0014 * e / (c[i] - sl))); i = j; continue
        i += 1
    return pd.DataFrame(out, columns=["i", "net"]).assign(sym=sym)


DAYS = [d for d in (2, 3, 5, 7, 10, 14, 21) for d in (d, -d)]


def slid(j):
    """Yardstick in the same weeks: every signal moved by 2-21 days, kept if it lands in the same kind of market."""
    sym, tf, k, where = j; x = Ctx(sym, tf); n = 86_400_000 // x.step
    fit = {"mixed": x.T == 0, "mixed above": (x.T == 0) & (x.above200() == 1), "above": x.above200() == 1, "below": x.above200() == 0}[where]
    i0 = np.flatnonzero(x.ok & fit & (x.move(4) <= -k * x.D)); out = []
    for d in DAYS:
        i = i0 + d * n; i = i[(i > 0) & (i < len(x.c) - 2)]; i = i[fit[i]]
        if len(i): out.append(trade(x, i, 1, "X4"))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=KEEP)


def log_once(name, tr, params):
    seen = {q["name"] for q in map(json.loads, open(lab.REGISTRY)) if q["family"] == "bear"}
    if name in seen: s = lab.summary(tr); print(f"{name:46s} {lab.line(s)}   (logged before)")
    else: s = lab.trial("bear", name, tr, params)
    return s


def report(tr, tf, k, where, yard):
    t = live(tr); y = pd.to_datetime(t.t, unit="ms").dt.year; g = t.groupby(t.t // lab.WEEK).net.sum(); d = lab.diff(tr, yard)
    print(f"    random buys in the same market, same exits {live(yard).net.mean():+.3f} R; gap {d['diff']:+.3f} [{d['lo']:+.3f},{d['hi']:+.3f}]")
    z = pd.concat(lab.pmap(slid, [(s, tf, k, where) for s in lab.MAJORS], 2), ignore_index=True); r = lab.summary(z, boot=0); d = lab.diff(tr, z)
    print(f"    same signals moved by 2-21 days {r['net']:+.3f} R ({r['n']} trades, win {r['win']:.0f}%); gap {d['diff']:+.3f} [{d['lo']:+.3f},{d['hi']:+.3f}]")
    print(f"    halves 2020-22 {t[y <= 2022].net.mean():+.3f} ({(y <= 2022).sum()}), 2023-24 {t[y >= 2023].net.mean():+.3f} ({(y >= 2023).sum()}) | total {t.net.sum():+.0f} R")
    print("    years", " ".join(f"{q}:{t[y == q].net.mean():+.2f}({(y == q).sum()})" for q in range(2020, 2025)), "| coins", " ".join(f"{a[:-4]}:{v:+.2f}({n})" for a, v, n in t.groupby("sym").net.agg(["mean", "size"]).itertuples()))
    print(f"    weeks with a trade {len(g)}, up {100 * (g > 0).mean():.0f}%, best {g.max():+.1f} R, worst {g.min():+.1f} R; without the best 5 / 10 weeks {without_best(t):+.3f} / {without_best(t, 10):+.3f}"
          f" | per trade {100 * (t.net * t.riskpct).mean():+.2f}% of price, stop {100 * t.riskpct.median():.1f}% away, stopped {100 * (t.why == 'SL').mean():.0f}% | at 0.25% cost {(t.gross - .0025 / t.riskpct).mean():+.3f} R, at 0.40% {(t.gross - .0040 / t.riskpct).mean():+.3f} R", flush=True)


def yardsticks(tf):
    """Random buys in the four kinds of market with the same exits; saved, so they are logged only the first time."""
    f = f"{OUT}/yard_final_{tf}.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    V = [dict(name="mixed", rule="random", p=dict(reg="mixed"), dir=1, ex="X4"), dict(name="mixed above", rule="random200", p=dict(side="above", reg="mixed"), dir=1, ex="X4")] \
      + [dict(name=q, rule="random200", p=dict(side=q), dir=1, ex="X4") for q in ("above", "below")]
    return run("yard_final", tf, V, family="bear-yardstick", show=False)


ROWS = [("ADDED TRADES, mixed market, fall 1.25 D", "mixed", 1.25, {"5m": "5m s2 size mixed k1.25 4h", "15m": "15m s1 bigfall fall 1.25D/4h mixed long X4"}),
        ("ADDED TRADES, mixed market above the 200-day average, fall 1.0 D", "mixed above", 1.0, {"5m": "5m s3 ema200 fall 1.0D/4h, mixed, above EMA200", "15m": "15m s5 fall 1.0D/4h, mixed, above EMA200"}),
        ("CONTEXT, the whole one-line filter, fall 1.0 D", "above", 1.0, {q: f"{q} discovery FINAL ABOVE the 200-day average, fall 1.0 D" for q in ("5m", "15m")}),
        ("REJECTED, below the 200-day average, fall 1.5 D", "below", 1.5, {q: f"{q} discovery FINAL BELOW the 200-day average, fall 1.5 D" for q in ("5m", "15m")})]

if __name__ == "__main__":
    for tf in ("5m", "15m"):
        yard = yardsticks(tf)
        up = evaluate.trades(fast_fall, tf, "discovery", workers=2); print(f"\n######## {tf}. Full uptrend, known rule: {len(live(up))} trades at {live(up).net.mean():+.3f} R")
        for title, where, k, name in ROWS:
            print(f"\n== {tf} {title}"); tr = evaluate.trades(fall_buy, tf, "discovery", workers=2, k=k, where=where)
            log_once(name[tf], tr, dict(k=k, where=where, stop_U=1.5, hold_h=4, dir=1)); report(tr, tf, k, where, yard[where])
            if where.startswith("mixed"):
                m = pd.concat(lab.pmap(rebuild, [(s, tf, k, where) for s in lab.MAJORS], 2)).merge(live(tr), on=["sym", "i"], how="outer", suffixes=("", "_l"), indicator=True)
                print(f"    rebuilt from raw candles, ten coins: {(m._merge != 'right_only').sum()} trades, bench {(m._merge != 'left_only').sum()}, same candle {(m._merge == 'both').sum()}, largest difference {(m.net - m.net_l).abs().max():.1e} R")
                d = lab.diff(tr, up); print(f"    per trade against the full-uptrend trades {d['diff']:+.3f} [{d['lo']:+.3f},{d['hi']:+.3f}]")
    print("\n== neighbour on 15m"); tr = evaluate.trades(fall_buy, "15m", "discovery", workers=2, k=1.25, where="mixed above")
    log_once("15m s5 fall 1.25D/4h, mixed, above EMA200", tr, dict(k=1.25, where="mixed above", stop_U=1.5, hold_h=4, dir=1)); print("   ", extra(tr))
