"""FAST-FALL BUY, second version: final rules as functions with the signature of candidates.py, so evaluate.run can take them as they are.

Entry (5m or 15m chart, buys only), read at the close of a chart candle, filled at the next open:
  1. The last daily candle that closed before this chart candle opened has its close above its EMA(200). At least 200 daily candles.
  2. fall = close[4 hours ago] - close is at least 1.0 x ATR(14) of that same daily candle.
  3. No open trade of this rule in this coin.
Risk = 1.5 x ATR(14) of the last 1h candle that closed before this chart candle opened; stop = signal close - risk.
  Plan A  everything out at signal close + 0.5 x fall, or 4 hours after the entry, or at the stop.
  Plan B  half out at signal close + 0.25 x fall, the stop then goes to the entry price (from the next candle on); the rest out at
          signal close + 0.75 x fall, or 4 hours after the entry, or at the stop.
  Plan C  (a sizing test, not a recommendation) plan A plus a second trade of the same size when the fall reaches 1.5 daily ATR. Most
          second trades start on the same candle as the first, so this is double size on big falls, with a deeper drawdown to match.
fall_buy goes straight into evaluate.run (plan A). two_targets returns finished trades, because lab.Exits has one first target for
all signals: filter by date, then lab.one_at_a_time.
"""
from fallmore_core import *
from fallmore_core import _plan
from evaluate import trades as ev_trades


def above(n):
    def f(x):
        r = np.sign(x["c"] - lab.ema(x["c"], n)); r[:200] = np.nan; return r
    return f


def fall_buy(b, btc, k=1.0, look_h=4, stop=1.5, hold_h=4, share=.5, ema_d=200, tp1R=0., f1=0., beR=0., late=0, cost=lab.COST, mode="signal", seed=5, days=0):
    c, st = b["c"], b["step"]; atr14 = lambda x: lab.atr(x["h"], x["l"], x["c"])
    D, U, T = K.ind(b, "1d", atr14), K.atr1h(b), K.ind(b, "1d", above(ema_d))
    fall = lab.shift(c, int(look_h * H / st)) - c; ok = (T > 0) & np.isfinite(U)
    i = np.flatnonzero(ok & (fall >= k * D)); reach = fall[i] / U[i]                       # size of the fall in 1h ATRs
    if mode == "random":                                                                  # random buys in the same market, target as far away as for the signals
        rng = np.random.default_rng(seed + sum(map(ord, b["sym"]))); q = np.flatnonzero(ok & (rng.random(len(c)) < 6 * st / DAY)); reach = rng.choice(reach, len(q)); i = q
    if mode == "slid":                                                                    # the same signals moved by whole days, kept if the daily filter still allows it
        j = i + int(days * DAY / st); good = (j >= 0) & (j < len(c) - 2); j, reach = j[good], reach[good]; good = ok[j]; i, reach = j[good], reach[good]
    i, reach = i[i + late < len(c) - 2], reach[i + late < len(c) - 2]; i = i + late; u = U[i]
    ev = pd.DataFrame(dict(i=i, dir=1, sl=c[i] - stop * u, tp2R=share * reach / stop if share else 0.))
    return ev, lab.Exits(tp1R=tp1R, f1=f1, tp2R=0., max_bars=int(hold_h * H / st), beR=beR, cost=cost), U


def two_targets(b, btc, first=.25, last=.75, f1=.5, be=1, **kw):
    """Plan B: every signal traded on its own, same columns as lab.simulate."""
    ev, x, U = fall_buy(b, btc, share=last, **kw); i = ev.i.to_numpy(np.int64); c = b["c"]; risk = c[i] - ev.sl.to_numpy(); far = ev.tp2R.to_numpy() * risk
    r = _plan(b["o"], b["h"], b["l"], c, i, ev.sl.to_numpy(), c[i] + far * first / last, f1, c[i] + far, be, x.max_bars, x.cost)
    ev["fill_i"], ev["exit_i"], ev["entry"], ev["gross"], ev["net"] = r[:, 0].astype(int), r[:, 1].astype(int), r[:, 2], r[:, 3], r[:, 4]
    ev["why"], ev["tp1hit"], ev["riskpct"], ev["filled"] = np.array(lab.WHY, dtype=object)[r[:, 5].astype(int)], r[:, 6], r[:, 7], r[:, 0] >= 0
    ev["t"], ev["sym"], ev["tf"], ev["hold_h"] = b["t"][i], b["sym"], b["tf"], (ev.exit_i - ev.fill_i + 1) * b["step"] / H
    return ev


def _b_one(j):
    sym, tf, kw = j; b = lab.bars(sym, tf); ev = two_targets(b, None, **kw)
    return lab.one_at_a_time(ev[(ev.i >= lab.WARMUP[tf]) & (ev.t >= lab.START)])


def b_trades(tf, **kw): return pd.concat(lab.pmap(_b_one, [(s, tf, kw) for s in lab.MAJORS], 2), ignore_index=True)


A = dict(share=.5)
B = dict(two=True)
YRS = {}


def years(tf):
    if tf not in YRS: YRS[tf] = sum(table(s, tf).years.iloc[0] for s in lab.MAJORS)
    return YRS[tf]


def go(name, tf="5m", family="fallmore", show=True, **kw):
    two = kw.get("two"); kw = {k: x for k, x in kw.items() if k != "two"}
    tr = b_trades(tf, **kw) if two else ev_trades(fall_buy, tf, "discovery", workers=2, **kw); s = lab.trial(family, f"final {tf} {name}", tr, kw | (dict(first=.25, last=.75, f1=.5, be=1) if two else {}), quiet=True); f = facts(tr, years(tf)); s.update(f)
    if show: print(f"{tf:3s} {name:40s} n={s['n']:5d} {f['a_year']:5.1f}/y win {s['win']:4.1f} gross {s['gross']:+.3f} net {s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t{s['t']:+5.1f} pf {s['pf']:4.2f} | R/y {f['R_year']:+5.1f} pct {f['pct']:+.2f} | "
                   f"{f['h1']:+.2f} {f['h2']:+.2f} no5 {f['no5']:+.2f} c+{s['coins_pos']} | sharpe {f['sharpe']:.2f} dd {f['dd']:.0f} worst week {f['worst_week']:.1f} hold {s['hold_h']:.1f}h", flush=True)
    return tr, s


def detail(tr, s):
    t = done(tr); print("      by year", s["by_year"], "| without the best 10 / 20 weeks", *(f"{t[~(t.t // lab.WEEK).isin(t.groupby(t.t // lab.WEEK).net.sum().nlargest(n).index)].net.mean():+.3f}" for n in (10, 20)))
    print("      by coin", " ".join(f"{a[:-4]} {m:+.2f}({n})" for a, m, n in t.groupby("sym").net.agg(["mean", "size"]).itertuples()))
    print(f"      out by {(100 * t.why.value_counts(normalize=True)).round(0).astype(int).to_dict()} | first target reached {100 * t.tp1hit.mean():.0f}% | average win {t.net[t.net > 0].mean():+.2f} R, average loss {t.net[t.net <= 0].mean():+.2f} R | stop {100 * t.riskpct.median():.1f}% of price"
          f" | at 0.25% cost {(t.gross - .0025 / t.riskpct).mean():+.3f}, at 0.40% {(t.gross - .0040 / t.riskpct).mean():+.3f}")
    st = lab.STEP[t.tf.iloc[0]]; a, z = t.t.to_numpy() + st, t.t.to_numpy() + ((t.exit_i - t.i) * st).to_numpy(); live = np.array([((a <= x) & (z > x)).sum() for x in a])
    print(f"      open at once over 10 coins: typical {np.median(live):.0f}, most {live.max()} | weeks with a trade {100 * t.t.floordiv(lab.WEEK).nunique() / 261:.0f}% | months in profit {100 * (t.groupby(pd.to_datetime(t.t, unit='ms').dt.to_period('M')).net.sum() > 0).mean():.0f}%", flush=True)


def second(first, deep):
    """Plan C: how the two trades sit together."""
    a, z = done(first), done(deep); n = same = inside = 0
    for sym, q in z.groupby("sym"):
        w = a[a.sym == sym]; i0, i1 = w.i.to_numpy(), w.exit_i.to_numpy()
        for i in q.i: n += 1; same += (i0 == i).any(); inside += ((i0 < i) & (i1 > i)).any()
    print(f"      second trades {n}: on the same candle as the first {100 * same / n:.0f}%, while the first is open {100 * inside / n:.0f}%, alone {100 * (n - same - inside) / n:.0f}%")


if __name__ == "__main__":
    fam = "fallmore-yardstick"
    for tf in ("5m", "15m"):
        for nm, P in (("plan A", A), ("plan B", B)):
            tr, s = go(nm, tf, **P); detail(tr, s)
            y, sy = go(nm + " random buys", tf, fam, show=False, mode="random", **P); g = lab.diff(tr, y); print(f"      random buys, same market and exits: win {sy['win']:.1f} net {sy['net']:+.3f} -> gap {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]")
            z = pd.concat([go(nm + f" slid {q}d", tf, fam, show=False, mode="slid", days=q, **P)[0] for q in (-5, -3, -2, 2, 3, 5)]); g = lab.diff(tr, z)
            print(f"      signals slid by 2, 3, 5 days both ways: win {100 * (done(z).net > 0).mean():.1f} net {done(z).net.mean():+.3f} -> gap {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]", flush=True)
            if nm == "plan A": a_, ya, za = tr, y, z
            if nm == "plan B": go(nm + " entered 1 candle late", tf, late=1, **P)
        d_, _ = go("fall of 1.5 alone", tf, k=1.5, **A); c_ = pd.concat([a_, d_], ignore_index=True); s = lab.trial("fallmore", f"final {tf} plan C", c_, dict(k=[1.0, 1.5], **A), quiet=True); s.update(facts(c_, years(tf)))
        print(f"{tf} plan C n={s['n']} {s['a_year']:.1f}/y win {s['win']:.1f} gross {s['gross']:+.3f} net {s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t{s['t']:+.1f} pf {s['pf']:.2f} | R/y {s['R_year']:+.1f} | {s['h1']:+.2f} {s['h2']:+.2f} no5 {s['no5']:+.2f} c+{s['coins_pos']} | sharpe {s['sharpe']:.2f} dd {s['dd']:.0f} worst week {s['worst_week']:.1f}")
        detail(c_, s); second(a_, d_); g = lab.diff(c_, ya); print(f"      against random buys {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]", flush=True)
