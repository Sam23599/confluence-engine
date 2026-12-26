"""Open interest study: definitions and shared tools. Written on 26 December 2026, 07:30, before any return was computed.

THE QUESTION: does open interest (or the long/short and taker ratios published with it) make short trades on 5m/15m charts better, more
frequent, or possible in falling markets? "No" is a full answer.

DATA. Binance 5-minute "metrics" (get_metrics.py). A row stamped T is the state at T: value / open interest equals the futures price at T, and its
taker ratio is that of the candle ending at T (oi_timing.py). So a row may be used at a candle close at T or later, never before.
  Reading at a close = the last row, at most 10 minutes old. Zero = missing. The feed counts as broken (only rows up to then are used to decide)
  - when three rows in a row bring no new value (missing or unchanged), or
  - when 20 or more flip-flops were seen in the last 24 hours (a move of over 6 usual ones taken back within 15 minutes): June 2024.
  A change over h hours needs a feed that was sound during those h hours and the hour before.
  d1h, d4h ... = change of open interest in coins (not USDT) in %. z1h, z4h ... = the same divided by the coin's usual change over that span (median size
  of the last 30 days / 0.6745), so -5 means a drop five times the usual size. Ratios are read as their rank in the last 30 days (0 to 1).

TRADES. 5m candles of the bench. fall = drop of the last 4 hours in daily ATRs. Daily trend up / mixed / down as in scalp 1.5. Fill at the next open, stop
  1.5 x 1h ATR, out after 4 hours, 0.14% costs, one trade at a time per coin. Shorts are the mirror image.

YARDSTICKS (logged as "oi yardstick", not counted as variants)
  - crash buys: the plain rule "fall >= L, or L + 0.35 in a mixed trend" on the same coins, dates and rows with a valid reading, with L set so that it makes
    the same number of trades (counts only). Same for rises, and for the daily downtrend (one level L).
  - ideas without a fall: random entries with the same side, exits and mix of daily trends (20 draws), and closes with the same price move.

QUESTIONS AND BUDGET (variants)
  1 crash buys (36): regression of the result on the fall and on the change of open interest over 1h and 4h; then filters and a sum of both.
  2 full daily downtrend (36): the same, plus holding 1 and 12 hours and the open interest of the whole market.
  3 short after a rise while open interest falls (24).
  4 open interest drops sharply within 15, 30 or 60 minutes: against the price move of that window, out after 1 or 4 hours (36), also when price moved
    less than 1.25 daily ATRs in 4 hours. Two sizes per window: about 100 and about 25 events a year per coin.
  5 breakouts with rising or falling open interest (28): first close beyond the last 144 candles (5m), 96 (15m) or 48 (1h); and main edition 2.3.
  6 ratios of all accounts, top traders and takers as filter and as trigger (24).

PASS MARK for a finalist (at most five): on discovery at least 0.10 R per trade better than its yardstick with t >= 3, at least 60 trades in at least 30
  weeks. Then on both checks (majors in 2025; seven other coins): positive after costs and better than the yardstick, which is again matched by counts only.
  t and ranges use whole weeks, because coins crash together.
WHAT CAN BE SEEN AT ALL. The discovery window holds about 276 falls of the 1.25 / 1.6 type and 126 falls of 1.25 in a downtrend. With 1.2 R spread per trade
  and week clusters, t = 3 needs a gap of about 0.25 R in the first group and about 0.5 R in the second; for open interest events (thousands) about 0.1 R.
  So "no" below means: nothing larger than that.

OUTCOME (added at 08:20, after 195 variants on discovery and one look at the checks)
  Open interest: no. Crash buys filtered by it are worse than a deeper fall with as many trades; events of open interest itself, short squeezes and breakouts do not pay their
  costs. In a full downtrend a fall with dropping open interest looked good on discovery (+0.25 R, t 2.3 to 2.7) but lost 0.3 to 0.6 R in 2025 and was no better than the plain fall
  on the other coins.
  Long/short ratio of all accounts: trading against its 30-day extremes for 24 hours passes the letter of the mark (0.16 to 0.20 R better than random entries, t 5, same sign on both
  checks), but only +0.03 to +0.05 R per trade after costs is left on the checks (t 0.7 to 1.6), carried by a few weeks, not clearly better than price alone, and nothing in
  downtrends. Real information, too small to trade alone."""
from __future__ import annotations
import functools, os, sys
import numpy as np, pandas as pd, numba as nb
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C, get_metrics
from evaluate import PARTS

GRID, MONTH = 300_000, 8640                                        # rows are 5 minutes apart; 30 days of rows
SPANS = {"15m": 3, "30m": 6, "1h": 12, "4h": 48, "24h": 288}
YEAR = 365.25 * 86_400_000


# --------------------------------------------------------------------------- the metrics rows
def rows(sym: str, edit=None) -> tuple[int, dict]:
    """The coin's rows on a regular 5-minute grid: place k holds the snapshot of t0 + k * 5 minutes. A snapshot between two grid points goes to the later
    one, so nothing is seen early. edit: optional function that changes the raw rows (tests)."""
    z = get_metrics.load(sym)
    if edit: z = edit(z)
    t = -(-z["t"] // GRID) * GRID; k = (t - t[0]) // GRID; out = {}
    for c in get_metrics.COLS[1:]:
        out[c] = np.full(int(k[-1]) + 1, np.nan); out[c][k] = np.where(z[c] > 0, z[c], np.nan)
    return int(t[0]), out


def broken(oi: np.ndarray) -> np.ndarray:
    """True where the feed cannot be trusted, judged from the rows up to then."""
    x = pd.Series(oi); same = x.isna() | (x == x.shift(1)); run = same.astype(int).groupby((~same).cumsum()).cumsum()
    lo = np.log(x.ffill(limit=2)); r = lo.diff(); u = r.abs().rolling(MONTH, min_periods=2000).median().shift(1) / .6745; big = (r.abs() > 6 * u).astype(float)
    seen = pd.Series(False, x.index)
    for w in (1, 2, 3):
        jump, back = r.shift(w), lo - lo.shift(w)
        seen |= (big.shift(w) == 1) & (np.sign(back) == -np.sign(jump)) & (back.abs() >= .75 * jump.abs()) & (back.abs() <= 1.25 * jump.abs())
    return ((run >= 3) | (seen.rolling(288, min_periods=1).sum() >= 20)).to_numpy()


def usual(d: pd.Series) -> pd.Series:
    return d.abs().rolling(MONTH, min_periods=MONTH // 3).median().shift(1) / .6745


def rank(x: pd.Series) -> pd.Series:
    return x.rolling(MONTH, min_periods=MONTH // 3).rank(pct=True)


def grid(sym: str, edit=None, ratios: bool = True) -> tuple[int, dict]:
    """All readings on the 5-minute grid."""
    t0, z = rows(sym, edit); bad = pd.Series(broken(z["oi"]).astype(float)); v = pd.Series(z["oi"]).ffill(limit=2); out = {}
    for nm, h in SPANS.items():
        d = 100 * (v / v.shift(h) - 1); d[bad.rolling(h + 12, min_periods=1).max() > 0] = np.nan
        out["d" + nm], out["z" + nm] = d, d / usual(d)
    if ratios:
        tak = np.log(pd.Series(z["tak"]))
        if sym in lab.MAJORS:                                      # the ratio is missing from January to May 2022: rebuild it from the futures candles
            f = lab.bars(sym, "5m", "futures"); k = (f["t"] + GRID - t0) // GRID; ok = (k >= 0) & (k < len(tak)) & (f["tb"] > 0) & (f["v"] > f["tb"])
            own = np.full(len(tak), np.nan); own[k[ok]] = np.log(f["tb"][ok] / (f["v"][ok] - f["tb"][ok])); tak = tak.fillna(pd.Series(own))
        out["tak1h"] = rank(tak.rolling(12, min_periods=9).mean()); out["tak15m"] = rank(tak.rolling(3).mean())
        for c in ("acc", "topn", "topv"): out[c] = rank(pd.Series(z[c]).ffill(limit=2))
    return t0, {k: x.to_numpy() for k, x in out.items()}


def at_close(b: dict, t0: int, g: dict, older: int = 0) -> dict:
    """The readings a trader has at each candle close: the grid row of that very moment (or `older` rows before it)."""
    k = (b["t"] + b["step"] - t0) // GRID - older; n = len(next(iter(g.values()))); ok = (k >= 0) & (k < n); k = np.clip(k, 0, n - 1)
    return {nm: np.where(ok, x[k], np.nan) for nm, x in g.items()}


# --------------------------------------------------------------------------- one coin with everything known at each close
@functools.lru_cache(4)
def coin(sym: str, part: str = "discovery", tf: str = "5m", older: int = 0) -> dict:
    """Candles, readings and the state of the market at each close. `live` = closes a signal may use in this part of the data."""
    where, _, lo, hi = PARTS[part]; b = lab.bars(sym, tf, where); c = b["c"]; h = 3_600_000 // b["step"]
    k = dict(sym=sym, b=b, U=C.atr1h(b), D=C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), T=C.ind(b, "1d", C.daily_up))
    k["fall"], k["fall1"] = (lab.shift(c, 4 * h) - c) / k["D"], (lab.shift(c, h) - c) / k["D"]; k["atrpct"] = 100 * k["U"] / c
    t0, g = grid(sym); k.update(at_close(b, t0, g, older)); k["year"] = pd.to_datetime(b["t"], unit="ms").year.to_numpy()
    k["live"] = np.isfinite(k["U"]) & np.isfinite(k["T"]) & np.isfinite(k["fall"]) & (np.arange(len(c)) >= lab.WARMUP[tf]) & (b["t"] >= max(lo, lab.START)) & (b["t"] < hi)
    return k


READ = ["T", "fall", "fall1", "atrpct", "d15m", "d30m", "d1h", "d4h", "z15m", "z30m", "z1h", "z4h", "z24h", "acc", "topv", "tak1h", "tak15m"]


def take(k: dict, i: np.ndarray, side, stop: float = 1.5, hold_h: float = 4, trail: float = 0, keep=READ) -> pd.DataFrame:
    """Every signal in i traded on its own, with the readings it was taken on. side: +1, -1 or an array."""
    b = k["b"]; d = np.broadcast_to(side, len(i)).astype(int); ev = pd.DataFrame(dict(i=i, dir=d, sl=b["c"][i] - d * stop * k["U"][i]) | {c: k[c][i] for c in keep})
    x = lab.Exits(0, 0, 0, max_bars=int(hold_h * 3_600_000 / b["step"]), trailR=0 if trail else -1, trail_atr=trail or 3)
    t = lab.simulate(b, ev, x, k["U"]); return t[t.filled & (t.why != "END")]


def _falls(j):
    sym, part, side, least, kw = j; k = coin(sym, part); m = k["live"] & (side * k["fall"] >= least); return take(k, np.flatnonzero(m), side, **kw)


def falls(part="discovery", side=1, least=.5, workers=5, **kw) -> pd.DataFrame:
    """All 5-minute closes after a fall (side 1: buys) or a rise (side -1: shorts) of at least `least` daily ATRs in 4 hours, each with its outcome.
    `size` is the size of the move in the direction that is traded against."""
    d = pd.concat(lab.pmap(_falls, [(s, part, side, least, kw) for s in PARTS[part][1]], workers), ignore_index=True); d["size"] = side * d.fall
    return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _span(j):
    sym, part = j; k = coin(sym, part); n = np.isfinite(k["z4h"]) & k["live"]
    return dict(sym=sym, all=n.sum(), up=(n & (k["T"] == 1)).sum(), mixed=(n & (k["T"] == 0)).sum(), down=(n & (k["T"] == -1)).sum())


@functools.lru_cache(8)
def coin_years(part="discovery") -> float:
    """Years of candles with a valid reading, added up over the coins."""
    return float(sum(r["all"] for r in lab.pmap(_span, [(s, part) for s in PARTS[part][1]], 5)) * GRID / YEAR)


# --------------------------------------------------------------------------- one trade at a time, equal numbers, comparisons
@nb.njit(cache=True)
def _free(g, i, x):
    keep, last, free = np.zeros(len(i), np.bool_), -1, -1
    for k in range(len(i)):
        if g[k] != last: last, free = g[k], -1
        if i[k] >= free: keep[k] = True; free = x[k]
    return keep


def single(d: pd.DataFrame) -> pd.DataFrame:
    """lab.one_at_a_time, faster; d must be sorted by coin and candle."""
    return d[_free(pd.factorize(d.sym)[0].astype(np.int64), d.i.to_numpy(np.int64), d.exit_i.to_numpy(np.int64))]


def level(d: pd.DataFrame, L: float) -> pd.Series:
    """The plain rule: size at least L, 0.35 more when the daily trend is mixed."""
    return d["size"] >= L + .35 * (d["T"] == 0)


def plain(d: pd.DataFrame, n: int) -> tuple[pd.DataFrame, float]:
    """The plain rule on the rows of d with (as nearly as possible) n trades. Only counts are used to find the level."""
    lo, hi = .5, 8.0
    for _ in range(26):
        mid = (lo + hi) / 2
        if len(single(d[level(d, mid)])) > n: lo = mid
        else: hi = mid
    a, b = single(d[level(d, lo)]), single(d[level(d, hi)]); L = lo if abs(len(a) - n) <= abs(len(b) - n) else hi
    return (a, L) if L == lo else (b, L)


def versus(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    """Difference of the average results with its t from whole weeks (both rules share the weeks). see = the gap that would give t = 3."""
    u, inv = np.unique(np.r_[a.t.to_numpy() // lab.WEEK, b.t.to_numpy() // lab.WEEK], return_inverse=True); n, k = len(a), len(u); e = np.zeros(k)
    ma, mb = a.net.mean(), b.net.mean(); np.add.at(e, inv[:n], (a.net.to_numpy() - ma) / n); np.add.at(e, inv[n:], -(b.net.to_numpy() - mb) / len(b))
    se = np.sqrt((e ** 2).sum() * k / max(k - 1, 1)); return dict(diff=ma - mb, t=(ma - mb) / se if se > 0 else 0.0, see=3 * se)


def five_weeks(t: pd.DataFrame) -> tuple[float, float]:
    """Share of the whole profit made in the best five weeks, and the average of all other trades."""
    w = t.t // lab.WEEK; s = t.net.groupby(w).sum().sort_values(ascending=False); return s.iloc[:5].sum() / s.sum(), t.net[~w.isin(s.index[:5])].mean()


def show(family: str, name: str, t: pd.DataFrame, yard: pd.DataFrame | None = None, params: dict | None = None, part="discovery", years: float | None = None, note="") -> dict:
    """Log a variant and print it next to its yardstick."""
    s = lab.trial(family, name if part == "discovery" else f"{part} {name}", t, params, where=part, quiet=True); y = years or coin_years(part)
    if s["n"] < 5: print(f"{name:44s} n={s['n']} (too few)", flush=True); return s
    o = f"{name:44s} n={s['n']:5d} {s['n'] / y:6.1f}/yr win {s['win']:3.0f}% net {s['net']:+.3f} t {s['t']:+4.1f} wks {s['weeks']:3d}"
    if yard is not None and len(yard) >= 5:
        v = versus(t, yard); o += f" | yard n={len(yard):5d} {yard.net.mean():+.3f} | diff {v['diff']:+.3f} t {v['t']:+4.1f} (needs {v['see']:.2f})"; s |= {"yard": yard.net.mean(), "diff": v["diff"], "dt": v["t"], "see": v["see"]}
    print(o + ("  " + note if note else ""), flush=True); return s


def ols(d: pd.DataFrame, cols: list[str], y="net") -> tuple[np.ndarray, np.ndarray]:
    """Result of each close on the columns; every coin and 4-hour block has the same weight, errors by week. Returns the slopes and their t."""
    ep = d.sym + (d.t // (4 * 3_600_000)).astype(str); w = 1 / ep.map(ep.value_counts()).to_numpy(float); X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
    A = (X * w[:, None]).T @ X; P = np.linalg.pinv(A, hermitian=True); be = P @ ((X * w[:, None]).T @ d[y].to_numpy(float)); e = (d[y].to_numpy(float) - X @ be) * w
    _, inv = np.unique(d.t.to_numpy() // lab.WEEK, return_inverse=True); G = np.zeros((inv.max() + 1, X.shape[1])); np.add.at(G, inv, X * e[:, None])
    V = P @ (G.T @ G) @ P; return be[1:], (be / np.sqrt(np.maximum(np.diag(V), 1e-12)))[1:]


def random_entries(part: str, side: int, trends=(1, 0, -1), per_day=3.0, draws=20, seed=5, **kw) -> pd.DataFrame:
    """Random closes with a valid reading in the given daily trends, `draws` independent sets, one at a time within each set."""
    return pd.concat(lab.pmap(_random, [(s, part, side, tuple(trends), per_day, draws, seed, kw) for s in PARTS[part][1]], 5), ignore_index=True)


def _random(j):
    sym, part, side, trends, per_day, draws, seed, kw = j; k = coin(sym, part); rng = np.random.default_rng(seed + sum(map(ord, sym))); ok = k["live"] & np.isfinite(k["z4h"]) & np.isin(k["T"], trends); out = []
    for q in range(draws):
        t = take(k, np.flatnonzero(ok & (rng.random(len(ok)) < per_day * GRID / 86_400_000)), side, **kw); out.append(lab.one_at_a_time(t).assign(draw=q))
    return pd.concat(out)
