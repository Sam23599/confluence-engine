"""Shared test bench for strategy research. Every experiment goes through here so results are comparable.

    import lab
    b  = lab.bars("BTCUSDT", "15m")                      candles of the DISCOVERY set (10 majors, to end of 2024)
    ev = pd.DataFrame(dict(i=..., dir=..., sl=...))       one row per signal, i = index of the signal candle
    tr = lab.simulate(b, ev, lab.Exits(tp1R=2, f1=.5, tp2R=3, max_bars=96))
    lab.trial("family", "variant name", tr, params={...})  prints the summary and writes it to the registry

Rules built in
- A signal is known at the close of candle i. Market orders fill at the open of i+1. Limit orders fill when price
  reaches them, for `exp` candles.
- Inside one candle the stop is hit before the target. A candle that opens beyond the stop exits at its open.
- A limit fill and a target inside the same candle is not credited.
- Trailing and break-even stops are updated at candle close and act from the next candle.
- R = result in units of the planned risk (distance from the planned entry to the stop). Costs are taken off in R.
- `trial` counts every variant: the number tried is part of the result.
"""
from __future__ import annotations
import json, os, sys, time
from dataclasses import dataclass, asdict, replace
import numpy as np
import pandas as pd
import numba as nb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "data", "research")
CACHE = os.path.join(ROOT, "cache")
REGISTRY = os.path.join(HERE, "registry.jsonl")
REGISTRY_CHECKS = os.path.join(HERE, "registry_validation.jsonl")          # looks at validation or locked data
sys.path.insert(0, os.path.join(HERE, "..", "python"))

MAJORS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "AVAXUSDT"]
VALID_COINS = ["TRXUSDT", "NEARUSDT", "SUIUSDT", "UNIUSDT", "ZECUSDT", "BCHUSDT", "DOTUSDT"]
STEP = {"5m": 300_000, "15m": 900_000, "30m": 1_800_000, "1h": 3_600_000, "2h": 7_200_000, "4h": 14_400_000, "1d": 86_400_000}
WARMUP = {"5m": 12096, "15m": 4000, "30m": 2016, "1h": 1008, "2h": 1008, "4h": 1008}   # candles left out at the start of each coin
START = int(pd.Timestamp("2020-01-01", tz="UTC").timestamp() * 1000)
COST = 0.0014                                                             # round trip, fraction of position value


# --------------------------------------------------------------------------- candles
def bars(sym: str, tf: str = "15m", where: str = "discovery") -> dict:
    """Closed candles as numpy arrays: t (open time, ms), o h l c v, qv (quote volume), n (trades), tb (taker buys)."""
    z = np.load(os.path.join(ROOT, where, f"{sym}_5m.npz"))
    a = {k: z[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")}
    if tf != "5m":
        a = resample(a, STEP[tf])
    a["sym"], a["tf"], a["step"] = sym, tf, STEP[tf]
    return a


def resample(a: dict, step: int) -> dict:
    k = a["t"] // step
    first = np.flatnonzero(np.concatenate([[True], k[1:] != k[:-1]]))
    last = np.concatenate([first[1:], [len(k)]]) - 1
    out = dict(t=k[first] * step, o=a["o"][first], h=np.maximum.reduceat(a["h"], first), l=np.minimum.reduceat(a["l"], first),
               c=a["c"][last])
    out.update({x: np.add.reduceat(a[x], first) for x in ("v", "qv", "n", "tb") if x in a})
    return out


def frame(b: dict) -> pd.DataFrame:
    """The layout engine.build_features expects."""
    return pd.DataFrame(dict(time=b["t"], open=b["o"], high=b["h"], low=b["l"], close=b["c"], volume=b["v"]))


def htf(b: dict, tf: str) -> dict:
    """Higher-timeframe candles built from b, plus `map`: for each candle of b, the index of the last higher-timeframe
    candle that had CLOSED by the time that candle closed (-1 if none)."""
    a = resample({k: b[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb")}, STEP[tf])
    close_t = a["t"] + STEP[tf]
    a["map"] = np.searchsorted(close_t, b["t"] + b["step"], side="right") - 1
    return a


def htf_pine(b: dict, tf: str) -> dict:
    """Like htf(), but with the timing of a non-repainting TradingView request: during a higher-timeframe candle the
    script sees the one before it, also on the last chart candle inside it. Final versions must use this one."""
    a = resample({k: b[k] for k in ("t", "o", "h", "l", "c", "v", "qv", "n", "tb") if k in b}, STEP[tf])
    a["map"] = np.searchsorted(a["t"], b["t"], side="right") - 2
    return a


def up(x: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Bring a higher-timeframe series down to the chart using htf()['map']."""
    out = np.full(len(m), np.nan)
    ok = m >= 0
    out[ok] = np.asarray(x, float)[m[ok]]
    return out


# --------------------------------------------------------------------------- indicators (numba, no look-ahead)
@nb.njit(cache=True)
def ema(x, n):
    a, out, y = 2.0 / (n + 1), np.empty(len(x)), np.nan
    for i in range(len(x)):
        y = x[i] if np.isnan(y) else a * x[i] + (1 - a) * y
        out[i] = y
    return out


@nb.njit(cache=True)
def rma(x, n):
    a, out, y = 1.0 / n, np.empty(len(x)), np.nan
    for i in range(len(x)):
        if not np.isnan(x[i]):
            y = x[i] if np.isnan(y) else a * x[i] + (1 - a) * y
        out[i] = y
    return out


@nb.njit(cache=True)
def atr(h, l, c, n=14):
    tr = np.empty(len(c)); tr[0] = h[0] - l[0]
    for i in range(1, len(c)):
        tr[i] = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
    return rma(tr, n)


def sma(x, n): return pd.Series(x).rolling(n).mean().values
def std(x, n): return pd.Series(x).rolling(n).std(ddof=0).values
def highest(x, n): return pd.Series(x).rolling(n).max().values
def lowest(x, n): return pd.Series(x).rolling(n).min().values
def prank(x, n): return pd.Series(x).rolling(n).rank(pct=True).values
def shift(x, k): out = np.full(len(x), np.nan); out[k:] = x[:len(x) - k] if k else x; return out


def rsi(c, n=14):
    d = np.diff(c, prepend=np.nan)
    u, w = rma(np.where(np.isnan(d), np.nan, np.maximum(d, 0)), n), rma(np.where(np.isnan(d), np.nan, np.maximum(-d, 0)), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100 - 100 / (1 + u / w)


def adx(h, l, c, n=14):
    u, d = np.diff(h, prepend=np.nan), -np.diff(l, prepend=np.nan)
    p, m = np.where((u > d) & (u > 0), u, 0.0), np.where((d > u) & (d > 0), d, 0.0)
    a = atr(h, l, c, n); pdi, mdi = 100 * rma(p, n) / a, 100 * rma(m, n) / a
    with np.errstate(divide="ignore", invalid="ignore"):
        dx = 100 * np.abs(pdi - mdi) / (pdi + mdi)
    return rma(np.where(np.isfinite(dx), dx, np.nan), n)


def macd_hist(c, f=12, s=26, g=9):
    m = ema(c, f) - ema(c, s)
    return m - ema(m, g)


# --------------------------------------------------------------------------- trade simulation
@dataclass(frozen=True)
class Exits:
    tp1R: float = 2.0          # first target in R (0 = none)
    f1: float = 0.5            # part closed there
    tp2R: float = 3.0          # final target in R (0 = none). A column "tp2R" in the signals overrides it
    max_bars: int = 96         # time stop in candles after the fill (0 = none)
    beR: float = 0.0           # move the stop to entry once price has gone this many R in favour (0 = never)
    trailR: float = -1.0       # start trailing once price has gone this many R in favour (-1 = never, 0 = at once)
    trail_atr: float = 3.0     # trailing distance: highest high since entry minus this many ATRs
    cost: float = COST         # round trip
    be1: bool = False          # move the stop to entry after the first target (from the next candle)


WHY = ["none", "SL", "TP1", "TP2", "TIME", "TRAIL", "BE", "END", "FLIP"]


@nb.njit(cache=True)
def _sim(o, h, l, c, a, I, D, PX, SL, EXP, TP1, TP2, f1, max_bars, beR, trailR, trail_atr, cost, LV, be1):
    n, m = len(c), len(I)
    out = np.full((m, 11), np.nan)     # fill_i, exit_i, entry, risk, gross, net, why, mfe, mae, tp1hit, riskpct
    for k in range(m):
        i, d, sl0 = I[k], D[k], SL[k]
        lim = not np.isnan(PX[k])
        ref = PX[k] if lim else c[i]
        risk = (ref - sl0) * d
        out[k, 0] = -1; out[k, 6] = 0
        out[k, 1] = i + 1
        if risk <= 0 or i + 1 >= n:
            continue
        out[k, 3] = risk; out[k, 10] = risk / ref
        fi, e = i + 1, o[i + 1] if i + 1 < n else np.nan
        if lim:
            fi = -1
            last = min(i + EXP[k], n - 1)
            for j in range(i + 1, last + 1):
                if (l[j] <= ref) if d == 1 else (h[j] >= ref):
                    fi = j
                    e = min(ref, o[j]) if d == 1 else max(ref, o[j])
                    break
            if fi < 0:
                out[k, 1] = last
                continue
        if (e - sl0) * d <= 0:
            out[k, 1] = fi
            continue
        sl, stage, real, rem, why, xi, xp = sl0, 0, 0.0, 1.0, 0, n - 1, np.nan
        best, worst, tag = e, e, 1
        tp1 = ref + d * TP1[k] * risk if TP1[k] > 0 else np.nan
        tp2 = ref + d * TP2[k] * risk if TP2[k] > 0 else np.nan
        for j in range(fi, n):
            hit = (l[j] <= sl) if d == 1 else (h[j] >= sl)
            if hit:
                xp = sl
                if j > fi and ((o[j] < sl) if d == 1 else (o[j] > sl)):
                    xp = o[j]                                # opened beyond the stop
                why, xi = tag, j
                worst = min(worst, xp) if d == 1 else max(worst, xp)
                break
            can = (not lim) or j > fi
            if can:
                best = max(best, h[j]) if d == 1 else min(best, l[j])
            worst = min(worst, l[j]) if d == 1 else max(worst, h[j])
            if can and stage == 0 and not np.isnan(tp1) and ((h[j] >= tp1) if d == 1 else (l[j] <= tp1)):
                real += f1 * (tp1 - e) * d / risk; rem = 1.0 - f1; stage = 1
                if rem <= 1e-9:
                    why, xi, xp = 2, j, tp1
                    break
            if can and not np.isnan(tp2) and ((h[j] >= tp2) if d == 1 else (l[j] <= tp2)):
                why, xi, xp = 3, j, tp2
                break
            if max_bars > 0 and j - fi >= max_bars:
                why, xi, xp = 4, j, c[j]
                break
            if LV[j] != 0 and (LV[j] == d or LV[j] == 2) and j + 1 < n:       # told to leave: out at the next open
                why, xi, xp = 8, j + 1, o[j + 1]
                break
            # stop management for the next candle, from what is known at this close
            gain = (best - e) * d / risk
            if be1 and stage == 1 and (e - sl) * d > 0:                      # to entry once the first target is banked
                sl, tag = e, 6
            if beR > 0 and gain >= beR and (e - sl) * d > 0:
                sl, tag = e, 6
            if trailR >= 0 and gain >= trailR and not np.isnan(a[j]):
                ts = best - d * trail_atr * a[j]
                if (ts - sl) * d > 0:
                    sl, tag = ts, 5
        if why == 0:
            why, xi, xp = 7, n - 1, c[n - 1]
        gross = real + rem * (xp - e) * d / risk
        out[k, 0], out[k, 1], out[k, 2] = fi, xi, e
        out[k, 4], out[k, 5], out[k, 6] = gross, gross - cost * e / risk, why
        out[k, 7], out[k, 8], out[k, 9] = (best - e) * d / risk, (worst - e) * d / risk, stage
    return out


def simulate(b: dict, ev: pd.DataFrame, x: Exits = Exits(), atr_series: np.ndarray | None = None, leave: np.ndarray | None = None) -> pd.DataFrame:
    """ev needs i, dir, sl; optional px (limit price), exp (candles a limit lives, default 24), tp1R, tp2R (targets per signal). Extra columns
    are kept. leave: one value per candle, 1 = longs get out, -1 = shorts get out, 2 = both (at the next open).
    Returns ev with the outcome of each signal traded on its own."""
    a = atr(b["h"], b["l"], b["c"]) if atr_series is None else atr_series
    m = len(ev)
    get = lambda col, d, ty: ev[col].to_numpy(ty) if col in ev else np.full(m, d, ty)
    r = _sim(b["o"], b["h"], b["l"], b["c"], a, get("i", 0, np.int64), get("dir", 1, np.int64), get("px", np.nan, float),
             get("sl", np.nan, float), get("exp", 24, np.int64), get("tp1R", x.tp1R, float), get("tp2R", x.tp2R, float), x.f1, x.max_bars,
             x.beR, x.trailR, x.trail_atr, x.cost, np.zeros(len(a), np.int8) if leave is None else np.asarray(leave, np.int8), x.be1)
    out = ev.reset_index(drop=True).copy()
    out["fill_i"], out["exit_i"] = r[:, 0].astype(int), r[:, 1].astype(int)
    for k, col in ((2, "entry"), (3, "risk"), (4, "gross"), (5, "net"), (7, "mfe"), (8, "mae"), (9, "tp1hit"), (10, "riskpct")):
        out[col] = r[:, k]
    out["why"] = np.array(WHY, dtype=object)[r[:, 6].astype(int)]
    out["filled"] = out["fill_i"] >= 0
    out["t"] = b["t"][out["i"].to_numpy(int)]
    out["hold_h"] = np.where(out["filled"], (out["exit_i"] - out["fill_i"] + 1) * b["step"] / 3.6e6, np.nan)
    out["sym"], out["tf"] = b["sym"], b["tf"]
    return out


def one_at_a_time(tr: pd.DataFrame) -> pd.DataFrame:
    """Keep the signals a trader could take with one order or position at a time per coin and chart."""
    keep = np.zeros(len(tr), bool)
    tr = tr.sort_values(["sym", "tf", "i"], kind="stable")
    free, last = -1, None
    for k, (s, tf, i, x) in enumerate(zip(tr["sym"], tr["tf"], tr["i"], tr["exit_i"])):
        if (s, tf) != last:
            free, last = -1, (s, tf)
        if i >= free:
            keep[k] = True
            free = x
    return tr[keep]


# --------------------------------------------------------------------------- statistics
WEEK = 7 * 86_400_000


def summary(tr: pd.DataFrame, col: str = "net", boot: int = 2000, seed: int = 1) -> dict:
    """tr: simulated signals (unfilled ones are dropped). Confidence range from resampling whole calendar weeks."""
    t = tr[tr["filled"] & (tr["why"] != "END")]
    if len(t) < 5:
        return dict(n=len(t))
    R, G = t[col].to_numpy(), t["gross"].to_numpy()
    wk = t["t"].to_numpy() // WEEK
    u, inv = np.unique(wk, return_inverse=True)
    S, N = np.bincount(inv, R), np.bincount(inv).astype(float)
    mean = R.mean()
    e = S - mean * N                                                       # cluster-robust error of the mean
    se = np.sqrt((e ** 2).sum()) / N.sum() * np.sqrt(len(u) / max(len(u) - 1, 1))
    rng = np.random.default_rng(seed)
    if boot:
        w = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), boot)
        bs = (w @ S) / np.maximum(w @ N, 1)
        lo, hi = np.percentile(bs, [5, 95])
    else:
        lo = hi = np.nan
    pos, neg = R[R > 0].sum(), -R[R <= 0].sum()
    yrs = t.groupby("sym")["t"].agg(lambda x: max((x.max() - x.min()) / (365.25 * 86_400_000), 0.05)).sum()
    d = dict(n=len(t), per_year=len(t) / yrs, win=100 * (R > 0).mean(), gross=G.mean(), net=mean, lo=lo, hi=hi,
             t=mean / se if se > 0 else 0.0, pf=pos / neg if neg > 0 else np.inf, total=R.sum(), weeks=len(u),
             cost=(G - R).mean(), hold_h=t["hold_h"].median(), coins_pos=int((t.groupby("sym")[col].mean() > 0).sum()),
             coins=t["sym"].nunique())
    y = pd.to_datetime(t["t"], unit="ms").dt.year
    d["by_year"] = {int(k): round(float(v), 3) for k, v in t.groupby(y)[col].mean().items()}
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in d.items()}


def line(s: dict) -> str:
    if s.get("n", 0) < 5:
        return f"n={s.get('n', 0)} (too few)"
    return (f"n={s['n']:6d} ({s['per_year']:6.0f}/yr/coin) win={s['win']:4.1f}% gross={s['gross']:+.3f} net={s['net']:+.3f} "
            f"[{s['lo']:+.3f},{s['hi']:+.3f}] t={s['t']:+.1f} PF={s['pf']:.2f} hold={s['hold_h']:.0f}h coins+={s['coins_pos']}/{s['coins']}")


def trial(family: str, name: str, tr: pd.DataFrame, params: dict | None = None, where: str = "discovery", quiet=False) -> dict:
    """Summarise a variant, print it and append it to the registry. Use this for EVERY variant you look at."""
    s = summary(tr)
    with open(REGISTRY if where == "discovery" else REGISTRY_CHECKS, "a") as f:
        f.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), where=where, family=family, name=name,
                                params=params or {}, result=s), default=float) + "\n")
    if not quiet:
        print(f"{name:46s} {line(s)}", flush=True)
    return s


def diff(a: pd.DataFrame, b: pd.DataFrame, boot: int = 4000, seed: int = 3) -> dict:
    """Is variant a better than variant b? Resamples weeks for both together. Returns the difference in net R per
    trade, its 90% range and the share of resamples where a is better."""
    f = lambda t: t[t["filled"] & (t["why"] != "END")]
    a, b = f(a), f(b)
    wa, wb = a["t"].to_numpy() // WEEK, b["t"].to_numpy() // WEEK
    u = np.unique(np.concatenate([wa, wb])); k = len(u)
    A, B = np.searchsorted(u, wa), np.searchsorted(u, wb)
    Sa, Na = np.bincount(A, a["net"], k), np.bincount(A, minlength=k)
    Sb, Nb = np.bincount(B, b["net"], k), np.bincount(B, minlength=k)
    w = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), boot)
    d = (w @ Sa) / np.maximum(w @ Na, 1) - (w @ Sb) / np.maximum(w @ Nb, 1)
    return dict(diff=round(float(a["net"].mean() - b["net"].mean()), 4), lo=round(float(np.percentile(d, 5)), 4),
                hi=round(float(np.percentile(d, 95)), 4), p_better=round(float((d > 0).mean()), 3))


def random_signals(b: dict, n: int, lo: int, seed: int = 7, atr_mult=(1.0, 3.0)) -> pd.DataFrame:
    """Random candle, random direction, stop a random 1-3 ATR away: the yardstick for 'no edge'."""
    rng = np.random.default_rng(seed)
    i = np.sort(rng.integers(lo, len(b["c"]) - 200, n))
    d = rng.choice([1, -1], n)
    a = atr(b["h"], b["l"], b["c"])[i]
    return pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * rng.uniform(*atr_mult, n) * a))


def pmap(fn, items, workers: int = 8):
    """Run fn over items in separate processes (fn must be defined at module level of a script)."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))
