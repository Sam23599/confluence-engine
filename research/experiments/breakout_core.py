"""Trend breakouts: the shared pieces used by the other breakout_*.py scripts.

The rule in words: when a candle closes beyond the highest high (lowest low) of the last `lb` DAYS, and the trend filter
agrees, enter at the next open in that direction. The stop sits `stop` ATRs from the signal close. From the first close
on, the stop trails `trail` ATRs behind the best price since entry. There is no target.
Lookbacks are in days and ATRs come from the 1h or 4h candles, so the same rule means the same thing on every chart.

A rule is a dict: lb, unit ("1h"/"4h" = which ATR), stop, trail, and optional filters (see `mask`).
unit "1hp" is the form a chart script can reproduce exactly on 5m, 15m and 1h: both the level and the ATR come from the 1h
candles that had closed before the current hour began.
"""
import os, sys, tempfile
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

FAMILY = "breakout"
OUT = os.environ.get("BREAKOUT_OUT", os.path.join(tempfile.gettempdir(), "breakout_trades"))   # trade lists, throw-away
DAY = 86_400_000
COLS = ["t", "atr_1h", "atr_4h", "tr_4h", "tr_1d", "btc_tr_4h", "btc_tr_1d", "body", "wick_up", "wick_dn", "range_atr",
        "vol_ratio_1d", "atr_rank", "bbw_rank", "d50_4h", "d50_1d", "mom_30d", "adx_4h"]
KEEP = ["vid", "sym", "tf", "i", "t", "dir", "fill_i", "exit_i", "entry", "riskpct", "gross", "net", "why", "filled", "hold_h", "mfe", "mae"]


def coin(sym, tf, cols=COLS):
    b = lab.bars(sym, tf)
    f = feats.load(sym, tf, columns=cols)
    assert len(f) == len(b["t"]) and (f["t"].to_numpy() == b["t"]).all()
    D = {k: f[k].to_numpy(np.float64) for k in cols if k != "t"}
    D["start"] = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
    return b, D


def hourly(b, D):
    """1h candles of this coin and, per chart candle, the index of the last one closed before the candle's hour began."""
    if "hr" not in D:
        x = lab.htf(b, "1h")
        x["prev"] = np.searchsorted(x["t"], b["t"] // 3_600_000 * 3_600_000, side="left") - 1
        D["hr"] = x
        D["ends_hour"] = (b["t"] + b["step"]) % 3_600_000 == 0
        D["atr_1hp"] = lab.up(lab.atr(x["h"], x["l"], x["c"]), x["prev"])
    return D["hr"]


def level(b, D, lb, unit="1h", closes=False):
    """Highest high and lowest low of the `lb` days before this candle."""
    k = ("lv", lb, unit == "1hp", closes)
    if k not in D and unit == "1hp":
        x = hourly(b, D); n = int(round(lb * 24))
        hi, lo = (x["c"], x["c"]) if closes else (x["h"], x["l"])
        D[k] = lab.up(lab.highest(hi, n), x["prev"]), lab.up(lab.lowest(lo, n), x["prev"])
    if k not in D:
        n = int(round(lb * DAY / b["step"]))
        D[k] = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
    return D[k]


def mask(b, D, r, d):
    """True where the rule signals in direction d (+1 long, -1 short). Everything is known at that candle's close."""
    hh, ll = level(b, D, r["lb"], r["unit"], r.get("closes", False))
    c = b["c"]
    with np.errstate(invalid="ignore"):
        m = (c > hh) if d == 1 else (c < ll)
        for col, key in (("tr_4h", "tr4"), ("tr_1d", "tr1d"), ("btc_tr_4h", "btc4"), ("btc_tr_1d", "btc1d"), ("mom_30d", "mom30"),
                         ("body", "body")):
            if key in r:                                              # signed readings: at least x in the trade direction
                m &= d * D[col] >= r[key]
        for col, key in (("range_atr", "size"), ("vol_ratio_1d", "vol"), ("atr_rank", "atr_rank"), ("adx_4h", "adx4")):
            if key + "_min" in r:
                m &= D[col] >= r[key + "_min"]
            if key + "_max" in r:
                m &= D[col] <= r[key + "_max"]
        if r.get("hour_close"):                                       # only candles that also close the hour
            m &= D["ends_hour"]
        if "wick_max" in r:                                           # wick on the breakout side, share of the candle
            m &= (D["wick_up"] if d == 1 else D["wick_dn"]) <= r["wick_max"]
        if "bbw_max" in r:                                            # squeeze on the candle before the breakout
            m &= lab.shift(D["bbw_rank"], 1) <= r["bbw_max"]
        if "ext4_max" in r:                                           # distance from the 4h EMA50 in 4h ATRs
            m &= d * D["d50_4h"] <= r["ext4_max"]
        if "fresh_h" in r:                                            # no close beyond the level in the last x hours
            raw = (c > hh) if d == 1 else (c < ll)
            k = int(round(r["fresh_h"] * 3_600_000 / b["step"]))
            m &= lab.shift(pd.Series(raw.astype(float)).rolling(k).max().values, 1) == 0
    return m


def trades(b, D, r, single=True):
    """Signals of one rule, simulated; single=True keeps what one position at a time could take."""
    if r["unit"] == "1hp":
        hourly(b, D)
    u = D["atr_" + r["unit"]]
    ii, dd = [], []
    for d in r.get("dirs", (1, -1)):
        i = np.flatnonzero(mask(b, D, r, d))
        i = i[(i >= D["start"]) & (i < len(b["c"]) - 2) & np.isfinite(u[i])]
        ii.append(i); dd.append(np.full(len(i), d))
    i, d = np.concatenate(ii), np.concatenate(dd)
    px = None
    if "limit_atr" in r:                                              # wait for a pullback of x ATRs from the signal close
        px = b["c"][i] - d * r["limit_atr"] * u[i]
    if r.get("limit_level"):                                          # wait for a retest of the broken level
        hh, ll = level(b, D, r["lb"], r["unit"]); px = np.where(d == 1, hh[i], ll[i])
    return finish(b, u, i, d, r, single, px)


def finish(b, u, i, d, r, single=True, px=None):
    k = np.argsort(i, kind="stable"); i, d = i[k], d[k]
    ev = pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * r["stop"] * u[i]))
    if px is not None:
        ev["px"] = px[k]; ev["exp"] = int(24 * 3_600_000 / b["step"])     # the order lives 24 hours
    if r.get("late"):                                                 # act this many candles after the signal
        ev["i"] += r["late"]; ev = ev[ev["i"] < len(b["c"]) - 2]
    hold = int(round(r["max_days"] * DAY / b["step"])) if r.get("max_days") else 0
    x = lab.Exits(tp1R=r.get("tp1R", 0), f1=r.get("f1", 0), tp2R=0, max_bars=hold, beR=r.get("be", 0.0), trailR=r.get("trail_from", 0.0), trail_atr=r["trail"],
                  cost=r.get("cost", lab.COST))
    tr = lab.simulate(b, ev, x, atr_series=u)
    return lab.one_at_a_time(tr) if single else tr


def with_trend_random(b, D, r, n, seed):
    """Yardstick: random candles, direction = the same trend filter, the same stop and trail."""
    if r["unit"] == "1hp":
        hourly(b, D)
    u, t = D["atr_" + r["unit"]], D["tr_4h"]
    ok = np.flatnonzero((np.abs(t) >= r.get("tr4", 0.9)) & np.isfinite(u))
    ok = ok[(ok >= D["start"]) & (ok < len(b["c"]) - 2)]
    i = np.sort(np.random.default_rng(seed).choice(ok, min(n, len(ok)), replace=False))
    return finish(b, u, i, np.sign(t[i]).astype(int), r, single=False)


def _job(a):
    sym, tf, rules, rnd = a
    b, D = coin(sym, tf)
    out = []
    for v, r in rules.items():
        out.append(trades(b, D, r).assign(vid=v)[KEEP])
    for v, r in rnd.items():
        out.append(with_trend_random(b, D, r, 3000, seed=lab.MAJORS.index(sym) + 1).assign(vid=v)[KEEP])
    return pd.concat(out, ignore_index=True)


def run(tf, rules, stage, rnd=None, coins=lab.MAJORS, workers=2):
    """All rules on all coins of one chart. Writes the trades taken to OUT and returns them."""
    os.makedirs(OUT, exist_ok=True)
    T = pd.concat(lab.pmap(_job, [(s, tf, rules, rnd or {}) for s in coins], workers), ignore_index=True)
    T.to_parquet(os.path.join(OUT, f"{stage}_{tf}.parquet"))
    return T


# ---------------------------------------------------------------- reading the results
CUT = int(pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000)


def slices(t):
    """Net R of one variant by half and by side (slices of trades already counted, not new variants)."""
    f = t[t.filled & (t.why != "END")]
    g = lambda x: x.net.mean() if len(x) else np.nan
    return dict(h1=g(f[f.t < CUT]), h2=g(f[f.t >= CUT]), long=g(f[f.dir == 1]), short=g(f[f.dir == -1]), risk=100 * f.riskpct.median(),
                pct=100 * (f.net * f.riskpct).mean())


def report(T, rules, tf, stage):
    """Log every variant and print one line each."""
    rows = {}
    for v, t in T.groupby("vid", sort=False):
        s = lab.trial(FAMILY, f"{tf} {stage} {v}", t, params=dict(rules.get(v, {}), tf=tf, stage=stage), quiet=True)
        if s["n"] < 5:
            print(f"{v:34s} n={s['n']} too few"); continue
        s.update(slices(t)); rows[v] = s
        print(f"{v:34s} n={s['n']:5d} {s['per_year']:4.0f}/y win={s['win']:4.1f} gross={s['gross']:+.3f} net={s['net']:+.3f} "
              f"t={s['t']:+.1f} PF={s['pf']:.2f} hold={s['hold_h']:4.0f}h risk={s['risk']:.1f}% net/trade={s['pct']:+.2f}% "
              f"| 20-22 {s['h1']:+.3f} 23-24 {s['h2']:+.3f} | L {s['long']:+.3f} S {s['short']:+.3f} | coins {s['coins_pos']}/{s['coins']}", flush=True)
    return pd.DataFrame(rows).T
