"""Shared parts of the "get more out of the fast-fall buy" experiments.

One table per coin and chart holds every candle after a noticeable fall (in any market) plus random candles for the yardsticks,
with all readings a rule may ask for. A variant is a filter on that table (text, so the registry shows the exact rule) plus an exit
plan. Every reading from a higher timeframe comes from the last candle that had closed before the chart candle opened
(lab.htf_pine), so the rules can be copied to TradingView as they are.

Units: D = ATR14 of the daily chart, U = ATR14 of the 1h chart. Falls and distances are in D, stops in U.
"""
import os, sys, gc, tempfile
from functools import partial
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import numba as nb
import lab
import candidates as K

H, DAY = 3_600_000, 86_400_000
OUT = os.environ.get("FALLMORE_OUT", os.path.join(tempfile.gettempdir(), "fallmore_out")); os.makedirs(OUT, exist_ok=True)
WIN = dict(f15=.25, f30=.5, f1=1, f2=2, f4=4, f8=8, f24=24)                    # name: hours
scaled = lambda f, hrs: f / (hrs / 4) ** .2                                    # equal rarity: a fall over 1h needs about 0.76 of the 4h size
KEEP = ["sym", "tf", "i", "t", "dir", "gross", "net", "filled", "why", "fill_i", "exit_i", "hold_h", "riskpct", "mfe", "mae", "tp1hit", "entry"]


def f3(x):
    """Trend in thirds, -1..+1: close against EMA50, EMA20 against EMA50, close against EMA200."""
    e20, e50, e200 = (lab.ema(x["c"], k) for k in (20, 50, 200))
    r = (np.sign(x["c"] - e50) + np.sign(e20 - e50) + np.sign(x["c"] - e200)) / 3; r[:200] = np.nan
    return r


def readings(b):
    c, h, l, v, st = b["c"], b["h"], b["l"], b["v"], b["step"]; n = lambda hrs: max(int(round(hrs * H / st)), 1)
    atr14 = lambda x: lab.atr(x["h"], x["l"], x["c"])
    D, U = K.ind(b, "1d", atr14), K.atr1h(b)
    R = dict(t=b["t"], c=c, U=U, D=D, T=K.ind(b, "1d", K.daily_up))
    with np.errstate(all="ignore"):
        for k, hrs in WIN.items(): R[k] = (lab.shift(c, n(hrs)) - c) / D
        R["Sall"] = np.fmax.reduce([scaled(R[k], x) for k, x in WIN.items()])                           # any window from 15m to 24h
        R["Smid"] = np.fmax.reduce([scaled(R[k], WIN[k]) for k in ("f1", "f2", "f4", "f8")])            # 1h to 8h
        cut = lambda y: np.where(np.arange(len(y)) < 200, np.nan, y)
        for k, w in (("a50", 50), ("a200", 200)):
            R[k] = K.ind(b, "1d", lambda x: cut(np.sign(x["c"] - lab.ema(x["c"], w))))
        R["cr"] = K.ind(b, "1d", lambda x: cut(np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50))))
        R["wk"], R["mo"] = (K.ind(b, "1d", lambda x: x["c"] / lab.shift(x["c"], k) - 1) for k in (7, 28))     # yesterday's close against 7 / 28 days earlier
        R["t4b"] = lab.shift(K.ind(b, "4h", f3), n(4))                                                  # 4h trend as it stood 4 hours ago
        p = K.place30(b); R["p30"], R["p30b"] = p, lab.shift(p, n(4))                                    # place in the 30-day range now / 4 hours ago
        R["vr"] = v / lab.shift(lab.sma(v, n(24)), 1)                                                   # this candle's volume against its 1-day average
        R["vrh"] = lab.sma(v, n(1)) / lab.shift(lab.sma(v, n(168)), n(1))                               # last hour's volume against the 7-day average
        R["rsi"] = lab.rsi(c, 14)
        for k, hrs in (("tk1", 24), ("tk7", 168)):                                                      # the last 4 hours broke the low of the day / week before them
            R[k] = lab.lowest(l, n(4)) < lab.shift(lab.lowest(l, n(hrs)), n(4))
        for k, w in (("e50h", 50), ("e200h", 200)):
            R[k] = (K.ind(b, "1h", lambda x: lab.ema(x["c"], w)) - c) / D                               # distance below the 1h average
        R["lo4"], R["hi4"], R["hi24"] = lab.lowest(l, n(4)), lab.highest(h, n(4)), lab.highest(h, n(24))
    return R


def table(sym, tf):
    """Rows: candles after a fall (sig) and random candles, about 12 a day (rnd). Cached outside the project."""
    p = os.path.join(OUT, f"table_{tf}_{sym}.pkl")
    if os.path.exists(p): return pd.read_pickle(p)
    b = lab.bars(sym, tf); R = readings(b); N = len(b["c"])
    ok = (np.arange(N) >= lab.WARMUP[tf]) & (b["t"] >= lab.START) & np.isfinite(R["U"]) & np.isfinite(R["T"]); ok[-2:] = False
    rng = np.random.default_rng(11 + sum(map(ord, sym)))
    rnd = ok & (rng.random(N) < 12 * b["step"] / DAY); sig = ok & (np.nan_to_num(R["Sall"], nan=-9) >= .5)
    i = np.flatnonzero(sig | rnd)
    d = pd.DataFrame({k: x[i] for k, x in R.items()}); d["i"], d["sig"], d["rnd"], d["years"] = i, sig[i], rnd[i], ok.sum() * b["step"] / (365.25 * DAY)
    d = d.astype({k: "float32" for k in d if d[k].dtype == "float64" and k not in ("c", "U", "D", "lo4", "hi4", "hi24", "years")})
    d.to_pickle(p); return d


@nb.njit(cache=True)
def _addsim(o, h, l, c, I, S1, L2, q1, q2, tpR, max_bars, cost):
    """Two-step entry. q1 of the size at the next open, q2 at the limit price L2 if touched later; one stop S1; everything out after
    max_bars from the first fill or at tpR x planned risk above the signal close. R = result / risk of the full plan."""
    m, n = len(I), len(c); out = np.full((m, 8), np.nan)          # fill, exit, entry, gross, net, why, second filled, riskpct
    for k in range(m):
        i = I[k]; out[k, 0], out[k, 1], out[k, 5] = -1, i + 1, 0
        full = q1 * (c[i] - S1[k]) + q2 * (L2[k] - S1[k])
        if i + 1 >= n or full <= 0: continue
        e1 = o[i + 1]
        if e1 <= S1[k]: continue
        e2, got, why, xi, xp = np.nan, False, 7, n - 1, c[n - 1]
        tp = c[i] + tpR * full if tpR > 0 else np.inf
        for j in range(i + 1, n):
            new = (not got) and q2 > 0 and l[j] <= L2[k]
            if new: got, e2 = True, (min(L2[k], o[j]) if j > i + 1 else min(L2[k], e1))
            if l[j] <= S1[k]:
                why, xi, xp = 1, j, (min(S1[k], o[j]) if j > i + 1 else S1[k]); break
            if h[j] >= tp and not new: why, xi, xp = 3, j, tp; break
            if j - i - 1 >= max_bars: why, xi, xp = 4, j, c[j]; break
        g = q1 * (xp - e1) + (q2 * (xp - e2) if got else 0.); paid = cost * (q1 * e1 + (q2 * e2 if got else 0.))
        out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4] = i + 1, xi, e1, g / full, (g - paid) / full
        out[k, 5], out[k, 6], out[k, 7] = why, 1. if got else 0., full / c[i]
    return out


@nb.njit(cache=True)
def _plan(o, h, l, c, I, S1, T1, f1, T2, be, max_bars, cost):
    """Two targets given as prices. f1 of the size at T1, the rest at T2, the stop or the time limit. be = 1: after T1 the stop moves
    to the entry price from the next candle on. Same order inside a candle as lab.simulate: stop, first target, second target, time."""
    m, n = len(I), len(c); out = np.full((m, 8), np.nan)          # fill, exit, entry, gross, net, why, first target hit, riskpct
    for k in range(m):
        i = I[k]; risk = c[i] - S1[k]; out[k, 0], out[k, 1], out[k, 5] = -1, i + 1, 0
        if i + 1 >= n or risk <= 0 or o[i + 1] <= S1[k]: continue
        e, sl, rem, got, why, xi, xp, tag = o[i + 1], S1[k], 1., 0., 7, n - 1, c[n - 1], 1
        for j in range(i + 1, n):
            if l[j] <= sl:
                why, xi, xp = tag, j, (min(sl, o[j]) if j > i + 1 else sl); break
            if rem == 1. and f1 > 0 and h[j] >= T1[k]: got += f1 * (T1[k] - e); rem = 1. - f1
            if h[j] >= T2[k]: why, xi, xp = 3, j, T2[k]; break
            if j - i - 1 >= max_bars: why, xi, xp = 4, j, c[j]; break
            if be == 1 and rem < 1. and sl < e: sl, tag = e, 6
        g = got + rem * (xp - e)
        out[k, 0], out[k, 1], out[k, 2], out[k, 3], out[k, 4] = i + 1, xi, e, g / risk, (g - cost * e) / risk
        out[k, 5], out[k, 6], out[k, 7] = why, 1. if rem < 1. else 0., risk / c[i]
    return out


def trades(b, d, v):
    """One variant on one coin. Keys: q (filter), stop (U) or low (stop = lowest low of the last 4h minus low x U, at least min_stop U away),
    hold (hours), tp1 / f1 (part closed at tp1 R), tp (R) or share (target = this share of the last 4h fall), be, leave (series name),
    q2 / at (second part of the size, limit at U below the signal close), share1 / R1 with f1 and be (first target of a two-target plan)."""
    e = d.query(v["q"]); i = e.i.to_numpy(np.int64); c, U = b["c"], e.U.to_numpy(float); st = b["step"]
    dist = v.get("stop", 1.5) * U
    if "low" in v: dist = np.maximum(c[i] - e.lo4.to_numpy(float) + v["low"] * U, v.get("min_stop", .75) * U)
    bars_ = int(round(v.get("hold", 4) * H / st)); lag = v.get("late", 0)
    ev = pd.DataFrame(dict(i=i + lag, dir=1, sl=c[i + lag] - dist))
    if "q2" in v or "share1" in v or "R1" in v:
        if "q2" in v: r = _addsim(b["o"], b["h"], b["l"], c, i, ev.sl.to_numpy(float), c[i] - v["at"] * U, 1 - v["q2"], v["q2"], v.get("tp", 0.), bars_, lab.COST)
        else:                                      # share1 / share: first and last target as a share of the 4h fall; R1 / R2: the same in R
            fall, up_ = (e.f4 * e.D).to_numpy(float), lambda k, r_: c[i + lag] + (v[k] * fall if k in v else v[r_] * dist if r_ in v else np.inf)
            r = _plan(b["o"], b["h"], b["l"], c, i + lag, ev.sl.to_numpy(float), up_("share1", "R1") + 0. * U, v.get("f1", .5), up_("share", "R2") + 0. * U, v.get("be", 0), bars_, v.get("cost", lab.COST))
        ev["fill_i"], ev["exit_i"], ev["entry"], ev["gross"], ev["net"] = r[:, 0].astype(int), r[:, 1].astype(int), r[:, 2], r[:, 3], r[:, 4]
        ev["why"], ev["tp1hit"], ev["riskpct"] = np.array(lab.WHY, dtype=object)[r[:, 5].astype(int)], r[:, 6], r[:, 7]
        ev["filled"], ev["t"], ev["sym"], ev["tf"], ev["mfe"], ev["mae"] = ev.fill_i >= 0, b["t"][i], b["sym"], b["tf"], np.nan, np.nan
        ev["hold_h"] = (ev.exit_i - ev.fill_i + 1) * st / H; return lab.one_at_a_time(ev)[KEEP]
    if "share" in v: ev["tp2R"] = np.maximum(v["share"] * (e.f4 * e.D).to_numpy(float), .25 * U) / dist
    x = lab.Exits(tp1R=v.get("tp1", 0), f1=v.get("f1", 0), tp2R=v.get("tp", 0), max_bars=bars_, beR=v.get("be", 0), cost=v.get("cost", lab.COST))
    return lab.one_at_a_time(lab.simulate(b, ev, x, np.ones(len(c)), leave=v["_leave"](b) if "_leave" in v else None))[KEEP]


def leave_series(name):
    """Get-out signals read at the candle close: 'rsi60' = chart RSI14 at 60 or more, 'ema50' = close back above the chart EMA50."""
    if name.startswith("rsi"): return lambda b: (lab.rsi(b["c"], 14) >= float(name[3:])).astype(np.int8)
    return lambda b: (b["c"] > lab.ema(b["c"], int(name[3:]))).astype(np.int8)


def _job(sym, V):
    out = {}
    for tf in sorted({v.get("tf", "5m") for v in V}):
        b, d = lab.bars(sym, tf), table(sym, tf)
        for v in V:
            if v.get("tf", "5m") != tf: continue
            w = dict(v, _leave=leave_series(v["leave"])) if "leave" in v else v
            out[v["name"]] = trades(b, d, w)
        out["years " + tf] = pd.DataFrame(dict(y=[d.years.iloc[0]])); del b, d; gc.collect()
    return out


def collect(V, workers=2):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex: parts = list(ex.map(partial(_job, V=V), lab.MAJORS))
    return {k: pd.concat([p[k] for p in parts], ignore_index=True) for k in parts[0]}


def done(t): return t[t.filled & (t.why != "END")]


def facts(tr, years):
    """Numbers lab.summary does not have: total R a year per coin, average result in % of price, halves, without the best 5 weeks."""
    t = done(tr); y = pd.to_datetime(t.t, unit="ms").dt.year; wk = t.t // lab.WEEK; best = t.groupby(wk).net.sum().nlargest(5).index
    m = lambda q: round(float(t[q].net.mean()), 3) if q.any() else np.nan
    w = t.groupby(wk).net.sum().reindex(range(int(wk.min()), int(wk.max()) + 1), fill_value=0.); o_ = t.sort_values("t").net.cumsum()
    return dict(sharpe=float(w.mean() / w.std() * 52 ** .5), dd=float((o_ - o_.cummax()).min()), worst_week=float(w.min()), a_year=len(t) / years, R_year=t.net.sum() / years, pct=float(100 * (t.net * t.riskpct).mean()), h1=m(y <= 2022), h2=m(y >= 2023), no5=m(~wk.isin(best)), sl=100 * (t.why == "SL").mean())


def run(tag, V, family="fallmore", show=True, extra=None):
    """Runs the variants, sends each through lab.trial and prints one line each."""
    R = collect(V); S = {}
    for v in V:
        tr, yrs = R[v["name"]], R["years " + v.get("tf", "5m")].y.sum()
        s = lab.trial(family, f"{tag} {v['name']}", tr, {k: x for k, x in v.items() if k != "name"}, quiet=True); S[v["name"]] = s
        if s.get("n", 0) < 5: print(f"{v['name']:44s} too few"); continue
        f = facts(tr, yrs); s.update(f)
        if show: print(f"{v['name']:44s} {f['a_year']:5.1f}/y win {s['win']:4.1f} net {s['net']:+.3f} [{s['lo']:+.2f},{s['hi']:+.2f}] t{s['t']:+5.1f} pf {s['pf']:4.2f} | R/y {f['R_year']:+5.1f} pct {f['pct']:+.2f} sl {f['sl']:2.0f}% | "
                       f"20-22 {f['h1']:+.2f} 23-24 {f['h2']:+.2f} no5 {f['no5']:+.2f} c+ {s['coins_pos']}/{s['coins']} hold {s['hold_h']:.1f}h", flush=True)
    return R, S


if __name__ == "__main__":
    # the bench must reproduce the round-one numbers before anything else (n 1239, +0.313 R on 5m and n 969, +0.259 R on 15m)
    B = "sig & T==1 & f4>=1"
    run("check", [dict(name="5m base", q=B), dict(name="5m base, two-step simulator with no second part", q=B, q2=0., at=.5),
                  dict(name="5m random buys, daily uptrend", q="rnd & T==1"), dict(name="15m base", q=B, tf="15m")], family="fallmore-yardstick")
