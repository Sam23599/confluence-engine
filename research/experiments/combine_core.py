"""Main edition, putting the parts together: shared pieces for the combine_*.py scripts. Discovery data, 1h candles.

    python experiments/combine_core.py        checks the simulator below against lab.simulate

Entry modules (signals taken from candidates.py, one array per coin: +1 buy, -1 sell, 0 nothing, known at the candle's close)
  BO20    close beyond the high/low of the 480 candles before it
  DEEP    daily trend 3 of 3, 4h trend at least 2 of 3 against it, close crosses the 1h EMA200 in the daily direction
  BO120   first close beyond the high/low of the 120 candles before it, with the full 4h trend
  SCORE   eight-reading trend score at +30 or above / -30 or below
  POS7, POS30   place in the 7-day / 30-day range above 0.65 / below 0.35
  EDGE    place in the 30-day range above 0.9 / below 0.1 with the full 4h trend

A plan is a dict (see PLAN). Stop, trail and tightening are measured in ATR14 of the 1h candles, read at the signal candle for
the first stop and at every candle's close for the trail. Fills are those of lab.simulate. `book` walks one coin candle by
candle, holds one position (or one plus one added unit) and also returns the running result in R at every close.
"""
import os, sys
import numpy as np
import pandas as pd
import numba as nb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab
import candidates as C

FAM, H = "combine", 3_600_000
T1 = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)
MID = int(pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000)
HOURS = (T1 - lab.START) // H
PLAN = dict(stop=3.0, trail=8.0, tp1=0.0, f1=0.0, tp2=0.0, f2=0.0, be=0, opp="ignore", same="ignore", add_at=0.0, tight=3.0,
            leave=None, flip_now=1, cost=lab.COST)
OPP = dict(ignore=0, close=1, reverse=2, tighten=3)
SAME = dict(ignore=0, reanchor=1, add=2)
WHY = np.array(["none", "SL", "TP1", "TP2", "TIME", "TRAIL", "BE", "END", "FLIP", "OPP"], dtype=object)


@nb.njit(cache=True)
def _book(o, h, l, c, A, sig, mod, lv, lo, stop, trail, tp1, f1, tp2, f2, be, opp, same, add_at, tight, cost, flip_now):
    n = len(c)
    out = np.full((n // 2 + 10, 14), np.nan)
    eq, busy = np.zeros(n), np.zeros(n, np.int8)
    act = np.zeros(2, np.bool_); D = np.zeros(2); E = np.zeros(2); K = np.zeros(2); SL = np.zeros(2); best = np.zeros(2); worst = np.zeros(2)
    real = np.zeros(2); rem = np.zeros(2); stage = np.zeros(2, np.int64); fi = np.zeros(2, np.int64); row = np.zeros(2, np.int64); tag = np.zeros(2, np.int64)
    m, done, go, out_all = 0, 0.0, 0, 0                       # go: direction to enter at the next open, out_all: reason to leave there
    for j in range(lo, n):
        # orders placed at the last close, filled at this open
        if out_all:
            for q in range(2):
                if act[q]:
                    g = real[q] + rem[q] * (o[j] - E[q]) * D[q] / K[q]
                    r = row[q]; out[r, 3] = j; out[r, 6] = g; out[r, 7] = g - cost * E[q] / K[q]; out[r, 8] = out_all
                    out[r, 9] = (best[q] - E[q]) * D[q] / K[q]; out[r, 10] = (worst[q] - E[q]) * D[q] / K[q]; out[r, 11] = stage[q]
                    done += out[r, 7]; act[q] = False
            out_all = 0
        if go != 0:
            i = j - 1; k = stop * A[i]; s0 = c[i] - go * k
            q = 1 if act[0] else 0
            if (o[j] - s0) * go > 0 and k > 0:
                act[q] = True; D[q] = go; E[q] = o[j]; K[q] = k; SL[q] = s0; best[q] = o[j]; worst[q] = o[j]; real[q] = 0.0; rem[q] = 1.0
                stage[q] = 0; fi[q] = j; tag[q] = 1; row[q] = m
                out[m, 0] = i; out[m, 1] = go; out[m, 2] = j; out[m, 4] = o[j]; out[m, 5] = k; out[m, 12] = mod[i]; out[m, 13] = q
                m += 1
            go = 0
        # inside the candle: stop first, then targets
        for q in range(2):
            if not act[q]: continue
            d, e, k = D[q], E[q], K[q]; xp = np.nan; why = 0
            if (l[j] <= SL[q]) if d > 0 else (h[j] >= SL[q]):
                xp = SL[q]
                if j > fi[q] and (o[j] - SL[q]) * d < 0: xp = o[j]
                why = tag[q]
                worst[q] = min(worst[q], xp) if d > 0 else max(worst[q], xp)
            else:
                best[q] = max(best[q], h[j]) if d > 0 else min(best[q], l[j])
                worst[q] = min(worst[q], l[j]) if d > 0 else max(worst[q], h[j])
                ref = c[fi[q] - 1]
                if tp1 > 0 and stage[q] == 0:
                    p = ref + d * tp1 * k
                    if (best[q] - p) * d >= 0:
                        real[q] += f1 * (p - e) * d / k; rem[q] -= f1; stage[q] = 1
                        if rem[q] <= 1e-9: xp = p; why = 2
                if why == 0 and tp2 > 0 and stage[q] < 2:
                    p = ref + d * tp2 * k
                    if (best[q] - p) * d >= 0:
                        x = min(f2, rem[q]); real[q] += x * (p - e) * d / k; rem[q] -= x; stage[q] = 2
                        if rem[q] <= 1e-9: xp = p; why = 3
            if why:
                g = real[q] + rem[q] * (xp - e) * d / k; r = row[q]
                out[r, 3] = j; out[r, 6] = g; out[r, 7] = g - cost * e / k; out[r, 8] = why
                out[r, 9] = (best[q] - e) * d / k; out[r, 10] = (worst[q] - e) * d / k; out[r, 11] = stage[q]
                done += out[r, 7]; act[q] = False
        # at the close: what to do at the next open, and tomorrow's stop
        a, open_ = A[j], act[0] or act[1]
        s = sig[j] if j + 1 < n else 0
        if open_:
            q0 = 0 if act[0] else 1; d = D[q0]
            if lv[j] != 0 and (lv[j] == d or lv[j] == 2) and j + 1 < n:
                out_all = 8
            if s == -d and out_all == 0:
                if opp == 1 or opp == 2: out_all = 9
                elif opp == 3:
                    for q in range(2):
                        if act[q] and (c[j] - d * tight * a - SL[q]) * d > 0: SL[q] = c[j] - d * tight * a; tag[q] = 5
            if out_all and flip_now and s == -d and (out_all == 8 or opp == 2):
                go = s
            if s == d and out_all == 0:
                if same == 1:
                    for q in range(2):
                        if act[q] and (c[j] - d * stop * a - SL[q]) * d > 0: SL[q] = c[j] - d * stop * a; tag[q] = 5
                elif same == 2 and not (act[0] and act[1]) and act[0] and (c[j] - E[0]) * d / K[0] >= add_at:
                    go = int(d)
        elif s != 0:
            go = s
        run = done
        for q in range(2):
            if not act[q]: continue
            d, e, k = D[q], E[q], K[q]
            run += real[q] + rem[q] * (c[j] - e) * d / k - cost * e / k
            if be and stage[q] >= 1 and (e - SL[q]) * d > 0: SL[q] = e; tag[q] = 6
            if trail > 0:
                ts = best[q] - d * trail * a
                if (ts - SL[q]) * d > 0: SL[q] = ts; tag[q] = 5
        eq[j] = run; busy[j] = act[0] + act[1]
    for q in range(2):
        if act[q]:
            g = real[q] + rem[q] * (c[n - 1] - E[q]) * D[q] / K[q]; r = row[q]
            out[r, 3] = n - 1; out[r, 6] = g; out[r, 7] = g - cost * E[q] / K[q]; out[r, 8] = 7
            out[r, 9] = (best[q] - E[q]) * D[q] / K[q]; out[r, 10] = (worst[q] - E[q]) * D[q] / K[q]; out[r, 11] = stage[q]
    return out[:m], eq, busy


# ---------------------------------------------------------------------------------------------- coins and signals
def arr(b, ev):
    s = np.zeros(len(b["c"]), np.int8); s[ev["i"].to_numpy(int)] = ev["dir"].to_numpy(int); return s


def coin(sym):
    """Candles, readings and module signals of one coin."""
    b, btc = lab.bars(sym, "1h"), lab.bars("BTCUSDT", "1h")
    c = b["c"]; S = C.score8(b, btc); T4 = C.ind(b, "4h", C.tr4); P = C.place30(b)
    f3 = lambda x: (np.sign(x["c"] - lab.ema(x["c"], 50)) + np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50)) + np.sign(x["c"] - lab.ema(x["c"], 200))) / 3
    pos = lambda k: (c - lab.lowest(b["l"], k)) / (lab.highest(b["h"], k) - lab.lowest(b["l"], k))
    K = dict(sym=sym, b=b, A=lab.atr(b["h"], b["l"], c), S=S, T4=T4, D1=np.nan_to_num(C.ind(b, "1d", f3)), P=P, p7=pos(168), p30=pos(720),
             lo=max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], lab.START))))
    q = lambda up, dn: (np.nan_to_num(up).astype(np.int8) - np.nan_to_num(dn).astype(np.int8)).astype(np.int8)
    with np.errstate(invalid="ignore"):
        K["sig"] = dict(BO20=arr(b, C.breakout(b, btc)[0]), DEEP=arr(b, C.deep_pullback(b, btc)[0]), BO120=arr(b, C.breakout120(b, btc)[0]),
                        SCORE=q(S >= 30, S <= -30), POS7=q(K["p7"] >= .65, K["p7"] <= .35), POS30=q(K["p30"] >= .65, K["p30"] <= .35),
                        EDGE=q((P > .9) & (T4 == 1), (P < .1) & (T4 == -1)))
    return K


_all = {}


def coins():
    if not _all:
        for s in lab.MAJORS: _all[s] = coin(s)
    return list(_all.values())


ORDER = ["DEEP", "BO20", "BO120", "EDGE", "POS30", "POS7", "SCORE"]      # who gets the name when several fire on one candle


def union(K, names, gate=None, side=0):
    """Signals of several modules in one array, plus who fired (index in ORDER). Opposite signals on one candle cancel.
    gate(K, d) -> True where direction d may be entered."""
    s, w = np.zeros(len(K["A"]), np.int8), np.full(len(K["A"]), -1, np.int64)
    tot = sum(K["sig"][k].astype(int) for k in names); any_ = np.zeros(len(s), bool); clash = np.zeros(len(s), bool)
    for k in sorted(names, key=ORDER.index):
        x = K["sig"][k]; new = (x != 0) & ~any_
        clash |= any_ & (x != 0) & (x != s)
        s[new] = x[new]; w[new] = ORDER.index(k); any_ |= x != 0
    s[clash] = 0
    if gate is not None:
        s = np.where((s == 1) & gate(K, 1), 1, np.where((s == -1) & gate(K, -1), -1, 0)).astype(np.int8)
    if side: s = np.where(s == side, s, 0).astype(np.int8)
    return s, w


def score_leave(K, x):
    """1 = longs out (score below -x), -1 = shorts out (score above x)."""
    return np.where(K["S"] < -x, 1, np.where(K["S"] > x, -1, 0)).astype(np.int8)


def book(K, s, w=None, **plan):
    """Trades and running result of one coin."""
    p = {**PLAN, **plan}; b, n = K["b"], len(K["A"])
    s = s.copy(); s[:K["lo"]] = 0
    lv = np.zeros(n, np.int8) if p["leave"] is None else (score_leave(K, p["leave"]) if np.isscalar(p["leave"]) else p["leave"](K))
    r, eq, busy = _book(b["o"], b["h"], b["l"], b["c"], K["A"], s, np.full(n, -1) if w is None else w, lv, K["lo"], p["stop"], p["trail"], p["tp1"], p["f1"],
                        p["tp2"], p["f2"], int(p["be"]), OPP[p["opp"]], SAME[p["same"]], p["add_at"], p["tight"], p["cost"], int(p["flip_now"]))
    i = r[:, 0].astype(int)
    t = pd.DataFrame(dict(i=i, dir=r[:, 1].astype(int), fill_i=r[:, 2].astype(int), exit_i=r[:, 3].astype(int), entry=r[:, 4], risk=r[:, 5], gross=r[:, 6], net=r[:, 7],
                          why=WHY[r[:, 8].astype(int)], mfe=r[:, 9], mae=r[:, 10], stage=r[:, 11], mod=r[:, 12].astype(int), leg=r[:, 13].astype(int)))
    t["riskpct"] = t.risk / b["c"][i]; t["t"] = b["t"][i]; t["xt"] = b["t"][t.exit_i]; t["hold_h"] = (t.exit_i - t.fill_i + 1.0); t["filled"] = True
    t["sym"], t["tf"] = K["sym"], "1h"
    e = np.full(HOURS, np.nan); k = ((b["t"] - lab.START) // H).astype(int); ok = (k >= 0) & (k < HOURS); e[k[ok]] = eq[ok]
    u = np.zeros(HOURS); u[k[ok]] = busy[ok]
    return t, pd.Series(e).ffill().fillna(0).to_numpy(), u


YEARS = None


def coin_years():
    global YEARS
    if YEARS is None: YEARS = sum((T1 - K["b"]["t"][K["lo"]]) / (365.25 * 24 * H) for K in coins())
    return YEARS


def run(names, gate=None, side=0, sigs=None, **plan):
    """A whole rule on all ten coins: (trades, hourly result per coin, share of time in the market)."""
    R = [book(K, *(union(K, names, gate, side) if sigs is None else (sigs[K["sym"]], None)), **plan) for K in coins()]
    return pd.concat([r[0] for r in R], ignore_index=True), np.array([r[1] for r in R]), np.array([r[2] for r in R])


# ---------------------------------------------------------------------------------------------- statistics
def ok(t): return t[t.why != "END"]


def fall(x):
    """Largest drop from an earlier high of a running result that starts at zero."""
    return float((np.maximum(np.maximum.accumulate(x), 0) - x).max())


def weekly(E): return np.diff(np.concatenate([np.zeros((len(E), 1)), E[:, 167::168]], axis=1), axis=1)


def stats(T, E, U):
    o = ok(T); pool = E.sum(0); W = weekly(E).sum(0); f = fall(pool); yr = coin_years(); g = lambda x: float(x.net.mean()) if len(x) else np.nan
    hw = pool[np.arange(167, len(pool), 168)]; under = hw < np.maximum.accumulate(hw); run_ = best = 0
    for x in under: run_ = run_ + 1 if x else 0; best = max(best, run_)
    wk = o.t // lab.WEEK; top5 = o.groupby(wk).net.sum().sort_values(ascending=False).index[:5]
    cf = [fall(e) for e in E]
    return dict(R_year=pool[-1] / yr, sharpe=W.mean() / W.std() * np.sqrt(52), fall_all=f, ratio=pool[-1] / 5 / f, fall_coin=float(np.median(cf)), fall_worst=float(max(cf)),
                under=best, time_in=float((U > 0).sum() / (yr * 365.25 * 24)), h1=g(o[o.t < MID]), h2=g(o[o.t >= MID]), long=g(o[o.dir == 1]), short=g(o[o.dir == -1]),
                n_long=int((o.dir == 1).sum()), n_short=int((o.dir == -1).sum()), no5=g(o[~wk.isin(top5)]), risk=100 * float(o.riskpct.median()))


def show(name, T, E, U, params=None, log=True, quiet=False):
    """Register the variant and print one line."""
    s = lab.trial(FAM, name, T, params or {}, quiet=True) if log else lab.summary(T, boot=0)
    s.update(stats(T, E, U))
    if not quiet:
        print(f"{name:44s} n={s['n']:5d} {s['n'] / coin_years():4.0f}/y win={s['win']:4.1f} net={s['net']:+.3f} t={s['t']:+.1f} PF={s['pf']:.2f} hold={s['hold_h']:4.0f}h | R/y {s['R_year']:5.1f} "
              f"Sharpe {s['sharpe']:4.2f} fall all {s['fall_all']:4.0f} coin {s['fall_coin']:4.0f} R/fall {s['ratio']:4.2f} in {100 * s['time_in']:2.0f}% under {s['under']:3d}w | "
              f"{s['h1']:+.2f}/{s['h2']:+.2f} | L {s['long']:+.2f} S {s['short']:+.2f} | c {s['coins_pos']} | no5 {s['no5']:+.2f}", flush=True)
    return s


# ---------------------------------------------------------------------------------------------- yardstick
def random_with_trend(per_year, seed, side=0, **plan):
    """Random candles while the 4h trend is complete, traded with it, same plan. per_year: signals offered per coin and year."""
    S = {}
    for z, K in enumerate(coins()):
        rng = np.random.default_rng(1000 * seed + z); T4 = np.nan_to_num(K["T4"])
        s = np.where(rng.random(len(T4)) < per_year / 8766, T4, 0).astype(np.int8)
        S[K["sym"]] = np.where(s == side, s, 0).astype(np.int8) if side else s
    return run(None, sigs=S, **plan)


def matched(n_target, seeds=10, side=0, **plan):
    """The yardstick with about as many trades as the rule it is compared with. Returns the average statistics over seeds."""
    lo_, hi_ = n_target / coin_years(), 8766.0
    for _ in range(12):
        p = np.sqrt(lo_ * hi_); n = len(ok(random_with_trend(p, 99, side, **plan)[0]))
        if n < n_target: lo_ = p
        else: hi_ = p
        if abs(n / n_target - 1) < .02: break
    rows, keep = [], []
    for z in range(seeds):
        T, E, U = random_with_trend(p, z, side, **plan); o = ok(T)
        rows.append(dict(n=len(o), win=100 * (o.net > 0).mean(), net=o.net.mean(), pf=o.net[o.net > 0].sum() / -o.net[o.net <= 0].sum(), **stats(T, E, U))); keep.append(o)
    return pd.DataFrame(rows), pd.concat(keep, ignore_index=True), p


def check():
    """Same signals, same plan, both simulators: every trade must agree."""
    worst = 0.0; n = 0
    for K in coins()[:4]:
        b = K["b"]; rng = np.random.default_rng(4)
        for names in (["BO20"], ["DEEP", "SCORE"], ["POS7"]):
            for p in (dict(stop=3, trail=8), dict(stop=4, trail=6, tp1=1.5, f1=1 / 3), dict(stop=2, trail=0, tp1=1, f1=.5, tp2=3, f2=1.0), dict(stop=5, trail=0, leave=30), dict(stop=3, trail=8, leave=0)):
                s, w = union(K, names); s = np.where(rng.random(len(s)) < .7, s, 0).astype(np.int8)
                t, eq, _ = book(K, s, w, **p, flip_now=0)
                i = np.flatnonzero(s); i = i[(i >= K["lo"]) & (i + 1 < len(s))]; d = s[i].astype(int)
                ev = pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * p["stop"] * K["A"][i]))
                lv = score_leave(K, p["leave"]) if "leave" in p else None
                x = lab.Exits(tp1R=p.get("tp1", 0), f1=p.get("f1", 0), tp2R=p.get("tp2", 0), max_bars=0, trailR=0 if p["trail"] else -1, trail_atr=p["trail"])
                r = lab.one_at_a_time(lab.simulate(b, ev, x, K["A"], lv)); r = r[r.filled]
                assert len(r) == len(t) and (r.i.to_numpy() == t.i.to_numpy()).all() and (r.exit_i.to_numpy() == t.exit_i.to_numpy()).all(), (K["sym"], names, p, len(r), len(t))
                worst = max(worst, float(np.abs(r.net.to_numpy() - t.net.to_numpy()).max())); n += len(t)
                assert abs(eq[-1] - t.net.sum()) < 1e-6, (eq[-1], t.net.sum())
    print(f"{n} trades compared, same candles, largest difference in net R {worst:.2e}")


if __name__ == "__main__":
    check()
    print("coin years", round(coin_years(), 1), {K["sym"][:-4]: {k: int(np.abs(v[K["lo"]:]).sum()) for k, v in K["sig"].items()} for K in coins()[:3]})
