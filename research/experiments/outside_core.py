"""Two gauges from outside Binance: definitions and shared tools. Written on 26 December 2026, 08:44, before any result was computed with them.

THE QUESTION: do (A) the Coinbase premium, the price in dollars on Coinbase against the price in USDT on Binance, a sign of demand from the US, or (B) DVOL, the implied
volatility of Bitcoin and Ether options on Deribit, make short trades or trend trades better? "No" is a full answer.

DATA (get_outside.py, nothing after 2025-12-31). Coinbase 5-minute candles exist only when there was a trade. DVOL has one value an hour, from 24 March 2021.
  Timing: a candle that opens at t is known at t + 5 minutes, a DVOL hour that opens at t is known at t + 1 hour (outside_timing.py proves both, and plants an error).

PREMIUM, on a regular 5-minute grid, in 0.01% (bp). Never a price carried forward: both candles must have opened at the same moment and must have trades.
  raw    10000 x ln(Coinbase close / Binance close) of the same 5-minute candle
  hour   middle value of raw over the last 12 candles (at least 4 of them);   now   over the last 6 candles (at least 3)
  day    middle value of raw over the last 288 candles (at least 96): the slow drift of the USDT rate
  usual  a coin's usual size of a reading: middle value of its absolute size in the last 30 days / 0.6745 (at least 10 days, and at least 0.2 bp)
  Readings:  p = (hour - day) / usual     n = (now - day) / usual     c4, c24 = change of `hour` over 4 and 24 hours / usual     r = rank of (hour - day) in the last 30 days, 0 to 1
             u = middle value over 12 candles of the premium with the USDT rate taken out, 10000 x ln(Coinbase / (Binance x USDT-USD)), / usual     ur = its rank in 30 days
             (USDT-USD on Coinbase, middle value of the last hour, from 2021)
  Every coin has its OWN reading (own pair; none in the first 30 days after a listing or relisting; none for BNB and TRX) and the MARKET reading (Bitcoin's), written with an m in front.
  `best` readings (b in front) = own where there is one, else the market's.

DVOL. Ether uses its own index, every other coin Bitcoin's.
  v30, v90 = rank of the last known hourly close in its last 720 / 2160 values     v4, v24 = change over 4 / 24 hours in % (log)
  vrp = ln(DVOL / realised volatility of the same coin, last 72 hourly closes, per year): how much more the option market expects than what has just happened

TRADES as in the bench. fall = drop of the last 4 hours in daily ATRs, daily trend up / mixed / down as in scalp 1.5, fill at the next open, stop 1.5 x 1h ATR, out after 4 hours,
  0.14% costs, one trade at a time per coin. Main edition: trades of engine_v2 "v2.3" (1h candles), readings at the signal candle's close, a short counts half (half risk).

YARDSTICKS (family "outside yardstick", not counted as variants), always on rows where the reading in question exists:
  crash buys        the plain rule "fall >= L (L + 0.35 in a mixed trend)" with L set by counts only, so that it makes as many trades
  main edition      the trades the filter throws out, and all trades; for DVOL also "calm by ATR" (rank of the 1h ATR in % within 720 hours) at the same number of trades
  premium extremes  random entries with the same sides and exits; price alone at its 30-day extremes with as many trades
  downtrend         the plain fall in a downtrend; random entries in a downtrend

QUESTIONS AND BUDGET (variants; every line of a regression counts as one)
  1 crash buys, daily trend up or mixed (26): 10 regression lines (bp, bn, mp, bc4, mu, v30, v90, v4, v24, vrp) of the result on falls of 0.75 or more, next to the size of the fall, the
    trend, and then also the last hour, the last 15 minutes and the ATR in %. Filters at L 0.75 and 1.25: own premium >= +1 or <= -1, market premium >= +1 or <= -1, DVOL up 5% or more in 4 hours,
    DVOL v30 >= 0.9 (12). Two sums "fall + weight x reading" (weights from the regression).
  2 main 2.3 (20): level (p), change over 4 and 24 hours on the side of the trade, own and market; corrected market level; DVOL v30 and v90 <= 0.67 and <= 0.33; DVOL with as many trades as
    "calm by ATR <= 0.67"; the same for breakouts only; vrp above its middle.
  3 premium as trigger (34): 12 regression lines (br, mr, mur, v30, v24, vrp on the next 4 and 24 hours, with past price moves known). With or against the premium at its 30-day extremes: own and
    market, 2% and 5% on each side, 4 hours (stop 1.5) and 24 hours (stop 3); corrected market premium at 2%.
  4 full daily downtrend (30): the regression for falls (10) and for shorts after rises (4); filters as in 1 for the market premium and DVOL (8); premium extremes 5% (4); buy when v30 >= 0.98 and
    short when v30 <= 0.02, 24 hours (2).
  Reserve 10. Total never above 120.
  ADDED at 08:52, after the first results (going with the market premium for 24 hours looked good, 4 hours only paid its costs), before these were computed: 10 follow-ups on discovery
    neighbours of that rule: 1% and 10% on each side, 2% held 12 and 48 hours (4); premium and price together, the average of the two 30-day ranks, with as many trades as the 2% rule, as the
    5% rule, and in a downtrend (3); DVOL at its 30-day high (buy) or low (short) for 24 hours in every trend (2); the 2% rule read once an hour with 720 hourly values, which a script can hold (1).
    The questions above need fewer lines than planned, so the total stays below 120.
  ADDED at 09:12, before they were computed: main 2.3 with the corrected market premium on the side of the trade came out well (t 2.9), so its three neighbours: the coin's own corrected premium, the
    market's as the middle value of 24 hours instead of one, and the realistic version in which a signal that is skipped leaves the place free for the next one (outside_frozen.py). That makes 120.
EXPECTED if the stories are true: a crash with a positive premium (offshore selling, US buyers there) rebounds more; trend trades with the premium on their side go further; breakouts start better
  from a low DVOL; a jump of DVOL in a crash means the panic is near its end. Both signs are tested, so a result against the story counts only with the same mark.

PASS MARK for a finalist (at most four, frozen in outside_frozen.py before the checks are opened): on discovery at least 0.10 R per trade better than its yardstick at the same number of trades with
  t >= 3, at least 60 trades in at least 30 weeks; the same sign on both checks. If nothing gets there, near misses (t >= 2) may be looked at once on the checks and are called "not proven" whatever
  comes out; if nothing reaches t 2 the checks stay closed. t and ranges use whole weeks. Also reported: share of the best five weeks, one candle late, stops filled a quarter of the way to the low.
WHAT CAN BE SEEN AT ALL. Scalp 1.5 has 781 trades on discovery, 1.2 R spread, in about 110 weeks: halves of it differ with t = 3 only when the gap is about 0.3 R. In main 2.3 (1,790 trades, 2.5 R
  spread) it takes about 0.5 R, for extremes of the premium (thousands of trades) about 0.1 R. "No" below means: nothing larger than that.

OUTCOME (added at 09:30, after 120 variants on discovery and one look at the checks with the four rules of outside_frozen.py)
  Crash buys: no. Every filter by the premium or DVOL is worse than a deeper fall with as many trades; a sum of fall and DVOL equals the plain fall.
  Main 2.3: no. Trades with the premium on their side mostly did a little better (t below 1). With the USDT rate taken out the split looked good (t 2.9), but once a skipped signal frees the place for the next
    one it is worth 0.09 R on discovery (t 2.3) and 0.03 to 0.04 R on the checks (t 0.3 and 0.9), where the fewer trades also earn less in total. DVOL adds nothing, also not beyond "calm by ATR".
  Premium as trigger: real information, too small to trade. From its 10% to its 90% point the next 4 hours move 0.03 daily ATRs further with it, on discovery (t 5.2) and again in 2025 (t 3.1), about
    the size of the costs. Following its 30-day extremes for 24 hours made +0.12 R up to 2024 (0.15 better than random entries, t 4.4, but only 0.05 better than price alone), then -0.04 R on the majors
    and -0.07 R on the other coins in 2025. The good average of the seven other coins (+0.08) comes from the same weeks of 2020 to 2024.
  DVOL at its 30-day high as a buy for 24 hours: +0.20 R on discovery, 0.23 better than random entries (t 3.2), and still positive on the checks (+0.04 and +0.12 R). But buying at a 30-day high of the
    ordinary ATR does the same: 0.08 R less on discovery (t 1.2), 0.07 and 0.02 R more on the checks. So it is volatility, not news from the option market.
  Full downtrend: the premium rule made +0.11 R there up to 2024 and -0.03 R in 2025. One lead is left, the DVOL buy only in a downtrend: +0.33 R on discovery (planned, but not
    frozen; t 1.9, 555 trades in 41 weeks). Split out of the frozen rule it made +0.16 R in 2025 (207 trades) and +0.27 R on the other coins (507). There a high ATR is no substitute (0.34 worse on
    discovery, t 2.9, computed after the look). Few separate episodes, not proven."""
from __future__ import annotations
import functools, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, candidates as C, engine_v2 as V, get_outside as G
from evaluate import PARTS
from experiments import oi_core as O                                     # only its tools for trades and comparisons, never its data
from experiments.oi_crowd import cut                                     # noqa: F401  (rows with the largest x that make n trades)

GRID, HOUR, MONTH, YEAR = 300_000, 3_600_000, 8640, 365.25 * 86_400_000
T0 = G.START                                                             # first row of the grid
OWN = ["p", "n", "c4", "c24", "r", "u", "ur", "lev"]                       # lev = hour - day in 0.01%, before it is divided by its usual size
DV = ["v30", "v90", "v4", "v24", "vrp"]
NAMES = ["raw"] + OWN + ["m" + x for x in OWN] + ["b" + x for x in OWN] + DV
FAMILY = "outside"
product = lambda sym: sym.replace("USDT", "-USD")


# --------------------------------------------------------------------------- readings on the 5-minute grid (row k = candle that opens at T0 + k x 5 minutes)
def source(name: str, edit=None) -> dict | None:
    """A stored file, after the test's edit. edit: function (name, arrays) -> arrays."""
    if not os.path.exists(os.path.join(G.OUT, f"{name}.npz")): return None
    z = G.load(name); z = {k: z[k] for k in z if k in "tohlcv"}; assert not len(z["t"]) or z["t"][-1] < G.END
    return edit(name, z) if edit else z


def on_grid(t: np.ndarray, x: np.ndarray, n: int) -> np.ndarray:
    k = (t - T0) // GRID; ok = (k >= 0) & (k < n); out = np.full(n, np.nan); out[k[ok]] = x[ok]; return out


def middle(x: np.ndarray, w: int, least: int) -> np.ndarray: return pd.Series(x).rolling(w, min_periods=least).median().to_numpy()
def usual(x: np.ndarray) -> np.ndarray: return np.maximum(pd.Series(np.abs(x)).rolling(MONTH, min_periods=MONTH // 3).median().shift(1).to_numpy() / .6745, .2)
def rank(x: np.ndarray, w: int = MONTH, least: int = MONTH // 3) -> np.ndarray: return pd.Series(x).rolling(w, min_periods=least).rank(pct=True).to_numpy()


def binance(sym: str, where: str, edit=None) -> tuple[dict, int]:
    b = lab.bars(sym, "5m", where); assert b["t"][-1] + GRID <= G.END, "candles from 2026"
    z = {k: b[k] for k in "tohlc"}; z = edit("bin_" + sym, z) if edit else z; return z, int((b["t"][-1] - T0) // GRID + 1)


def premium(sym: str, where: str, edit=None) -> dict | None:
    """Own readings of one coin, None if Coinbase does not have it."""
    s = source("cb_" + product(sym), edit)
    if s is None or not len(s["t"]): return None
    b, n = binance(sym, where, edit); s = {k: v[s["v"] > 0] for k, v in s.items()}
    cb, bn = on_grid(s["t"], s["c"], n), on_grid(b["t"], b["c"], n); raw = 1e4 * np.log(cb / bn)
    new = np.flatnonzero(np.diff(s["t"], prepend=s["t"][0] - 30 * 86_400_000) > 7 * 86_400_000)                                          # a listing or relisting: no reading for 30 days
    fresh = np.zeros(n, bool)
    for t in s["t"][new]: k = int((t - T0) // GRID); fresh[max(k, 0):max(k + MONTH, 0)] = True
    hour, now, day = middle(raw, 12, 4), middle(raw, 6, 3), middle(raw, 288, 96); out = dict(raw=raw)
    lag = lambda x, k: np.concatenate([np.full(k, np.nan), x[:-k]])
    for nm, x in (("p", hour - day), ("n", now - day), ("c4", hour - lag(hour, 48)), ("c24", hour - lag(hour, 288))): out[nm] = x / usual(x)
    out["lev"], out["r"] = hour - day, rank(hour - day); z = source("cb_USDT-USD", edit)
    if z is not None:
        rate = middle(on_grid(z["t"], z["c"], n), 12, 3); u = middle(raw - 1e4 * np.log(rate), 12, 4); out["u"], out["ur"] = u / usual(u), rank(u)
    else: out["u"] = out["ur"] = np.full(n, np.nan)
    return {k: np.where(fresh, np.nan, v) if k != "raw" else v for k, v in out.items()}


def dvol(sym: str, where: str, n: int, edit=None, early: bool = False) -> dict:
    """DVOL readings: hourly values, each used from the moment its hour is over. early = the planted error (value used at the start of its hour)."""
    z = source("dvol_ETH" if sym == "ETHUSDT" else "dvol_BTC", edit); c = z["c"]; lc = pd.Series(np.log(c)); b, _ = binance("ETHUSDT" if sym == "ETHUSDT" else "BTCUSDT", where, edit)
    over = (b["t"] + GRID) % HOUR == 0; x = pd.Series(b["c"][over], b["t"][over] + GRID); x = x[~x.index.duplicated()].reindex(np.arange(z["t"][0] - 80 * HOUR, z["t"][-1] + HOUR + 1, HOUR))
    rv = 100 * np.sqrt((np.log(x).diff() ** 2).rolling(72, min_periods=60).mean() * 24 * 365)                                          # index = end of the hour
    out = dict(v30=rank(c, 720, 360), v90=rank(c, 2160, 1080), v4=100 * lc.diff(4).to_numpy(), v24=100 * lc.diff(24).to_numpy(), vrp=np.log(c / rv.reindex(z["t"] + HOUR).to_numpy()))
    close = T0 + (np.arange(n) + 1) * GRID; known = z["t"] + (0 if early else HOUR); j = np.searchsorted(known, close, side="right") - 1; ok = (j >= 0) & (close - known[np.maximum(j, 0)] < 2 * HOUR)
    return {k: np.where(ok, v[np.maximum(j, 0)], np.nan) for k, v in out.items()}


def build(sym: str, where: str, edit=None, early: bool = False) -> dict:
    """All readings of a coin. Row k is known at T0 + (k + 1) x 5 minutes."""
    _, n = binance(sym, where); own, btc = premium(sym, where, edit), premium("BTCUSDT", where, edit); none = np.full(n, np.nan); fit = lambda x: np.concatenate([x, none])[:n]
    own = {k: fit(v) for k, v in own.items()} if own else {k: none for k in ["raw"] + OWN}; g = dict(own)
    for k in OWN: m = fit(btc[k]); g["m" + k] = m; g["b" + k] = np.where(np.isfinite(own[k]), own[k], m)
    return g | dvol(sym, where, n, edit, early)


def stored(sym: str, where: str) -> dict:
    """build(), kept on disk; made again when a downloaded file is newer."""
    p = os.path.join(G.OUT, f"readings_{sym}_{where}.npz"); need = ["cb_" + product(sym), "cb_BTC-USD", "cb_USDT-USD", "dvol_BTC", "dvol_ETH"]
    last = max(os.path.getmtime(q) for q in (os.path.join(G.OUT, f"{x}.npz") for x in need) if os.path.exists(q))
    if not os.path.exists(p) or os.path.getmtime(p) < max(last, os.path.getmtime(os.path.abspath(__file__))):
        q = f"{p}.{os.getpid()}.npz"; np.savez(q, **{k: v.astype("float32") for k, v in build(sym, where).items()}); os.replace(q, p)
    with np.load(p) as z: return {k: z[k] for k in z.files}


def at_close(b: dict, g: dict, ahead: int = 0) -> dict:
    """The readings a trader has at each candle close. ahead = the planted error (that many rows of the future)."""
    k = (b["t"] + b["step"] - T0) // GRID - 1 + ahead; n = len(next(iter(g.values()))); ok = (k >= 0) & (k < n); k = np.clip(k, 0, n - 1)
    return {nm: np.where(ok, x[k], np.nan) for nm, x in g.items()}


# --------------------------------------------------------------------------- one coin with everything known at each close
@functools.lru_cache(3)
def coin(sym: str, part: str = "discovery", tf: str = "5m") -> dict:
    where, _, lo, hi = PARTS[part]; b = lab.bars(sym, tf, where); c = b["c"]; h = HOUR // b["step"]; assert b["t"][-1] + b["step"] <= G.END
    k = dict(sym=sym, b=b, U=C.atr1h(b), D=C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), T=C.ind(b, "1d", C.daily_up)); k |= at_close(b, stored(sym, where))
    k["fall"], k["fall1"], k["atrpct"] = (lab.shift(c, 4 * h) - c) / k["D"], (lab.shift(c, h) - c) / k["D"], 100 * k["U"] / c
    if tf == "5m": k["fall15"] = (lab.shift(c, 3) - c) / k["D"]; k["prank"] = rank(c)
    k["live"] = np.isfinite(k["U"]) & np.isfinite(k["T"]) & np.isfinite(k["fall"]) & (np.arange(len(c)) >= lab.WARMUP[tf]) & (b["t"] >= max(lo, lab.START)) & (b["t"] < hi); return k


def _span(j):
    sym, part = j; k = coin(sym, part); m = k["live"]; o = dict(sym=sym, live=int(m.sum()))
    for x in NAMES: f = m & np.isfinite(k[x]); o |= {x: int(f.sum())} | {x + nm: int((f & (k["T"] == q)).sum()) for nm, q in ((" up", 1), (" mixed", 0), (" down", -1))}
    return o


@functools.lru_cache(4)
def spans(part: str = "discovery") -> pd.DataFrame: return pd.DataFrame(lab.pmap(_span, [(s, part) for s in PARTS[part][1]], 5)).set_index("sym")
def years(col: str = "bp", part: str = "discovery") -> float: return float(spans(part)[col].sum() * GRID / YEAR)           # years of closes with the reading, added up over the coins


# --------------------------------------------------------------------------- trades
READ = ["T", "fall", "fall1", "fall15", "atrpct", "prank"] + [x for x in NAMES if x != "raw"]


def _falls(j):
    sym, part, side, least, kw = j; k = coin(sym, part); return O.take(k, np.flatnonzero(k["live"] & (side * k["fall"] >= least)), side, keep=READ, **kw)


def falls(part="discovery", side=1, least=.5, **kw) -> pd.DataFrame:
    """All 5-minute closes after a fall (side 1: buys) or a rise (side -1: shorts) of at least `least` daily ATRs in 4 hours, each with its outcome."""
    d = pd.concat(lab.pmap(_falls, [(s, part, side, least, kw) for s in PARTS[part][1]], 5), ignore_index=True); d["size"] = side * d.fall
    return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _random(j):
    sym, part, side, trends, need, per_day, draws, seed, kw = j; k = coin(sym, part); rng = np.random.default_rng(seed + sum(map(ord, sym))); ok = k["live"] & np.isfinite(k[need]) & np.isin(k["T"], trends); out = []
    for q in range(draws): out.append(lab.one_at_a_time(O.take(k, np.flatnonzero(ok & (rng.random(len(ok)) < per_day * GRID / 86_400_000)), side, keep=["T"], **kw)).assign(draw=q))
    return pd.concat(out)


def random_entries(part, side, need, trends=(1, 0, -1), per_day=3.0, draws=10, seed=5, **kw) -> pd.DataFrame:
    """Random closes with a finite reading `need` in the given daily trends; `draws` independent sets, one trade at a time within each."""
    return pd.concat(lab.pmap(_random, [(s, part, side, tuple(trends), need, per_day, draws, seed, kw) for s in PARTS[part][1]], 5), ignore_index=True)


def mixed(a: pd.DataFrame, b: pd.DataFrame, share: float) -> pd.DataFrame:
    """Random buys a and random shorts b, thinned so that the share of buys is `share`."""
    if share in (0, 1): return a if share else b
    k = int(len(b) * share / (1 - share)); a, b = (a.sample(k, random_state=1), b) if k <= len(a) else (a, b.sample(int(len(a) * (1 - share) / share), random_state=1)); return pd.concat([a, b], ignore_index=True)


# --------------------------------------------------------------------------- main edition 2.3
def _main(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; k = coin(sym, part, "1h"); b = k["b"]; t = V.backtest(V.VERSIONS["v2.3"], {c: b[c] for c in "tohlc"} | dict(step=b["step"]), first=max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], max(lo, lab.START)))))
    t = t[t.t < hi]; i = t.i.to_numpy(); a = lab.atr(b["h"], b["l"], b["c"]); calm = lab.prank(a / b["c"], 720)
    return t.assign(sym=sym, tf="1h", filled=True, tp1hit=t.hit1, w=t["size"], T=k["T"][i], calm=calm[i], **{x: k[x][i] for x in NAMES if x != "raw"})


def main_trades(part="discovery") -> pd.DataFrame: return pd.concat(lab.pmap(_main, [(s, part) for s in PARTS[part][1]], 5), ignore_index=True)


def wmean(t): return float((t.w * t.net).sum() / t.w.sum()) if len(t) else np.nan


def wversus(a: pd.DataFrame, b: pd.DataFrame | None = None) -> dict:
    """Result per unit of risk of a, or a minus b, with its t from whole weeks."""
    z = [(a, 1.0)] + ([(b, -1.0)] if b is not None else []); wk = np.concatenate([x.t.to_numpy() // lab.WEEK for x, _ in z]); u, inv = np.unique(wk, return_inverse=True)
    e = np.concatenate([s * x.w.to_numpy() * (x.net.to_numpy() - wmean(x)) / x.w.sum() for x, s in z]); g = np.bincount(inv, e); k = len(u); se = np.sqrt((g ** 2).sum() * k / max(k - 1, 1)); d = sum(s * wmean(x) for x, s in z)
    return dict(diff=d, t=d / se if se > 0 else 0.0, see=3 * se)


# --------------------------------------------------------------------------- printing
def show(family, name, t, yard=None, params=None, part="discovery", need="bp", note="", years_=None):
    """O.show with the coin-years of the reading in question."""
    return O.show(f"{FAMILY} {family}", name, t, yard, params, part, years_ or years(need, part), note)


def sides(t): return " ".join(f"{nm} {t.net[t.dir == d].mean():+.2f} ({(t.dir == d).sum()})" for nm, d in (("buys", 1), ("shorts", -1)) if (t.dir == d).any())
def by_year(t): return " ".join(f"{k}: {g.mean():+.2f} ({len(g)})" for k, g in t.net.groupby(pd.to_datetime(t.t, unit="ms").dt.year))
