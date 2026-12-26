"""Confluence Engine, second generation. Every version after v1 is an entry in VERSIONS and stays runnable.

Two editions share this file:
    main   trend trades on 1-hour candles (shown on 5m, 15m or 1h charts), held for days
    scalp  short trades on 5-minute candles, held for hours

The same code runs in the backtest, in the live paper tracker and, line for line, in the Pine scripts:
    readings(candles)          what the script knows at each candle close (no future data)
    signals(version, r)        +1 buy / -1 sell / 0 nothing, per candle, with the stop price and which setup fired
    Position.on_candle(...)    one open trade followed candle by candle

Timing is TradingView's: during a higher-timeframe candle the script sees the one before it. A signal is read at a candle
close and filled at the next open. Inside a candle the stop counts before a target.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd

COST = 0.0014                                       # round trip, share of position value (0.07% per side)
STEP = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
HOUR = STEP["1h"]


# --------------------------------------------------------------------------- indicators
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def rma(x, n): return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
def highest(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def lowest(x, n): return pd.Series(x).rolling(n).min().to_numpy()


def back(x, k):
    """The value k candles ago."""
    out = np.full(len(x), np.nan)
    out[k:] = x[:len(x) - k]
    return out


def atr(c, n=14):
    pc = back(c["c"], 1)
    tr = np.fmax(c["h"] - c["l"], np.fmax(np.abs(c["h"] - pc), np.abs(c["l"] - pc)))
    return rma(tr, n)


def trend3(close):
    """Average of three signs: close against EMA50, EMA20 against EMA50, close against EMA200. +1 = all up, -1 = all down."""
    e20, e50, e200 = ema(close, 20), ema(close, 50), ema(close, 200)
    r = (np.sign(close - e50) + np.sign(e20 - e50) + np.sign(close - e200)) / 3
    r[:200] = np.nan                                # not enough candles for the 200 average yet
    return r


# --------------------------------------------------------------------------- candles
def candles(df: pd.DataFrame, tf: str) -> dict:
    """DataFrame with time (ms, open), open, high, low, close -> arrays."""
    return dict(t=df["time"].to_numpy("int64"), o=df["open"].to_numpy(float), h=df["high"].to_numpy(float),
                l=df["low"].to_numpy(float), c=df["close"].to_numpy(float), step=STEP[tf])


def resample(c: dict, tf: str) -> dict:
    k = c["t"] // STEP[tf]
    a = np.flatnonzero(np.concatenate([[True], k[1:] != k[:-1]]))
    z = np.concatenate([a[1:], [len(k)]]) - 1
    return dict(t=k[a] * STEP[tf], o=c["o"][a], h=np.maximum.reduceat(c["h"], a), l=np.minimum.reduceat(c["l"], a), c=c["c"][z], step=STEP[tf])


def seen(chart: dict, h: dict, x: np.ndarray) -> np.ndarray:
    """Bring a higher-timeframe reading to the chart: the value of the last candle that had closed when the chart candle
    opened. This is request.security(..., x[1], lookahead_on) in Pine."""
    j = np.searchsorted(h["t"] + h["step"], chart["t"], side="right") - 1
    return np.where(j >= 0, x[np.maximum(j, 0)], np.nan)


# --------------------------------------------------------------------------- versions
@dataclass(frozen=True)
class Setup:
    """How one kind of trade is opened and managed. Distances are in ATRs of the 1-hour chart."""
    key: str                        # B = 20-day breakout, P = deep pullback, F = fast fall
    stop: float                     # first stop, from the close of the signal candle
    trail: float = 0.0              # stop follows this far behind the best price (0 = it stays where it is)
    hold_h: float = 0.0             # time exit in hours (0 = none)
    tp1R: float = 0.0               # first take-profit in multiples of the risk (0 = none) ...
    tp1_fall: float = 0.0           # ... or as a share of the fall that was bought
    tp2_fall: float = 0.0           # final take-profit as a share of the fall (0 = none)
    part: float = 0.5               # share of the position closed at the first take-profit
    to_entry: bool = False          # after the first take-profit the stop moves to the entry price


@dataclass(frozen=True)
class Version:
    name: str
    edition: str                    # main or scalp
    chart: str                      # timeframe the signals are read on
    setups: tuple                   # in order of priority when two fire on the same candle
    note: str = ""
    days: int = 20                  # breakout: length of the range in days
    short_rules: bool = False       # no shorts in a full daily uptrend; cover once price has fallen 1.5 daily ATRs in 4 hours
    fall_up: float = 1.0            # fast fall: size needed (daily ATRs in 4 hours) when the daily trend is fully up ...
    fall_mixed: float = 0.0         # ... when it is neither fully up nor fully down (0 = no trade) ...
    fall_weekend: float = 0.0       # ... and on Saturday and Sunday (UTC) in a daily uptrend (0 = as on other days)
    month: bool = False             # trade only in the direction of the last 30 days
    short_risk: float = 1.0         # risk on a short, as a share of the normal risk
    ordinary_risk: float = 1.0      # risk on a fall smaller than STRONG, as a share of the normal risk


COVER = 1.5                         # size of the 4-hour fall (daily ATRs) that ends a short
FALL_H = 4                          # hours over which a fall is measured
STRONG = 1.6                        # a fall of this many daily ATRs or more is a strong one
MONTH = 720                         # hours in 30 days
_B, _P = Setup("B", 3.0, trail=8.0), Setup("P", 3.0, trail=8.0)
_F4 = Setup("F", 1.5, hold_h=4)
_F2 = Setup("F", 1.5, hold_h=4, tp1_fall=.25, tp2_fall=.75, to_entry=True)

VERSIONS = {v.name: v for v in [
    Version("v2.0", "main", "1h", (_B,), "20-day breakout with a wide trail"),
    Version("v2.1", "main", "1h", (_B, _P), "v2.0 plus the deep pullback"),
    Version("v2.2", "main", "1h", (_B, _P), "v2.1 plus two rules for shorts", short_rules=True),
    Version("v2.2 steady", "main", "1h", (Setup("B", 3.0, trail=8.0, tp1R=1.0), Setup("P", 3.0, trail=8.0, tp1R=1.0)),
            "v2.2 with half the position closed at 1R", short_rules=True),
    Version("v2.3", "main", "1h", (_B, _P), "v2.2, only with the 30-day move, half risk on shorts", short_rules=True, month=True, short_risk=.5),
    Version("v2.3 steady", "main", "1h", (Setup("B", 3.0, trail=8.0, tp1R=1.0), Setup("P", 3.0, trail=8.0, tp1R=1.0)),
            "v2.3 with half the position closed at 1R", short_rules=True, month=True, short_risk=.5),
    Version("v2.3 breakouts", "main", "1h", (_B,), "v2.3 without the pullback: a third fewer trades", short_rules=True, month=True, short_risk=.5),
    Version("s1.0", "scalp", "5m", (_F4,), "Fast-fall buy (1.0 daily ATR in 4 hours) in a daily uptrend, out after 4 hours"),
    Version("s1.1", "scalp", "5m", (_F4,), "Deeper fall (1.25), also in a mixed daily market", fall_up=1.25, fall_mixed=1.25),
    Version("s1.2", "scalp", "5m", (_F2,), "s1.1 plus smaller falls at weekends and two take-profits", fall_up=1.25, fall_mixed=1.25, fall_weekend=.75),
    Version("s1.2 hold", "scalp", "5m", (_F4,), "s1.2 without take-profits: out after 4 hours", fall_up=1.25, fall_mixed=1.25, fall_weekend=.75),
    Version("s1.3", "scalp", "5m", (_F2,), "s1.2 with half risk on falls below 1.6", fall_up=1.25, fall_mixed=1.25, fall_weekend=.75, ordinary_risk=.5),
    Version("s1.3 hold", "scalp", "5m", (_F4,), "s1.3 without take-profits: out after 4 hours", fall_up=1.25, fall_mixed=1.25, fall_weekend=.75, ordinary_risk=.5),
    Version("s1.4", "scalp", "5m", (_F2,), "s1.3, but a mixed market needs a deep fall (1.6)", fall_up=1.25, fall_mixed=1.6, fall_weekend=.75, ordinary_risk=.5),
    Version("s1.4 hold", "scalp", "5m", (_F4,), "s1.4 without take-profits: out after 4 hours", fall_up=1.25, fall_mixed=1.6, fall_weekend=.75, ordinary_risk=.5),
    Version("s1.5", "scalp", "5m", (_F4,), "Final: 1.25 in a daily uptrend, 1.6 in a mixed market, same risk on every trade, out after 4 hours", fall_up=1.25, fall_mixed=1.6),
    Version("s1.5 marks", "scalp", "5m", (_F2,), "s1.5 with two take-profits", fall_up=1.25, fall_mixed=1.6),
]}
SETUP_NAMES = {"F": "fast fall", "B": "20-day breakout", "P": "deep pullback"}


# --------------------------------------------------------------------------- readings and signals
def readings(chart: dict, step: int, higher: dict | None = None) -> dict:
    """Everything the rules look at, one value per chart candle. higher: optional ready-made {"1h","4h","1d"} candles (live);
    otherwise they are built from the chart candles (backtest)."""
    hi = {tf: (higher or {}).get(tf) or resample(chart, tf) for tf in ("1h", "4h", "1d")}
    h1, h4, d1 = hi["1h"], hi["4h"], hi["1d"]
    c = chart["c"]
    r = dict(chart, step=step, h1=h1, d_trend=seen(chart, d1, trend3(d1["c"])), q_trend=seen(chart, h4, trend3(h4["c"])))
    if step == HOUR:                                # on the 1h chart the candle that just closed is known: use its own values
        r["e200"], r["a1"], ago = ema(c, 200), atr(chart), back(c, MONTH)
    else:
        r["e200"], r["a1"], ago = (seen(chart, h1, x) for x in (ema(h1["c"], 200), atr(h1), back(h1["c"], MONTH)))
    r["month"] = np.sign(c - ago)                   # +1 above the price of 30 days ago, -1 below
    r["fall"] = (back(c, FALL_H * HOUR // step) - c) / seen(chart, d1, atr(d1))       # in daily ATRs, + = price fell
    r["weekend"] = (chart["t"] // STEP["1d"] + 3) % 7 >= 5                              # 1 January 1970 was a Thursday
    return r


def signals(v: Version, r: dict) -> dict:
    """For every candle: dir (+1, -1, 0), stop price, index of the setup, risk as a share of the normal one, and whether an open
    short should be covered."""
    c, n, T = r["c"], len(r["c"]), r["d_trend"]
    d, stop, which = np.zeros(n, int), np.full(n, np.nan), np.full(n, -1)
    with np.errstate(invalid="ignore"):
        full_up, full_down = T > .9, T < -.9
        for k, s in enumerate(v.setups):
            if s.key == "F":                        # price fell far enough within 4 hours for the kind of market it is in
                need = np.where(full_up, v.fall_up, np.where(np.isfinite(T) & ~full_down & (v.fall_mixed > 0), v.fall_mixed, np.inf))
                if v.fall_weekend:
                    need = np.where(full_up & r["weekend"], np.minimum(need, v.fall_weekend), need)
                up, dn = r["fall"] >= need, np.zeros(n, bool)
            elif s.key == "B":                      # hourly close beyond the range of the last `days` days
                hh, ll = seen(r, r["h1"], highest(r["h1"]["h"], v.days * 24)), seen(r, r["h1"], lowest(r["h1"]["l"], v.days * 24))
                on = (r["t"] + r["step"]) % HOUR == 0
                up, dn = on & (c > hh), on & (c < ll)
            else:                                   # daily trend one way, 4h pulled back, first close back across the 1h EMA200
                e, c1, e1 = r["e200"], back(c, 1), back(r["e200"], 1)
                up = full_up & (r["q_trend"] < -.3) & (c > e) & (c1 <= e1)
                dn = full_down & (r["q_trend"] > .3) & (c < e) & (c1 >= e1)
            if v.short_rules:
                dn = dn & ~full_up
            if v.month:
                up, dn = up & (r["month"] == 1), dn & (r["month"] == -1)
            new = (d == 0) & (up | dn) & np.isfinite(r["a1"])
            side = np.where(up, 1, -1)
            d = np.where(new, side, d); stop = np.where(new, c - side * s.stop * r["a1"], stop); which = np.where(new, k, which)
        cover = v.short_rules & (r["fall"] >= COVER)
        size = np.where(d == -1, v.short_risk, 1.0)
        for k, s in enumerate(v.setups):
            if s.key == "F":
                size = np.where((which == k) & ~(r["fall"] >= STRONG), v.ordinary_risk, size)
    return dict(dir=d, stop=stop, which=which, cover=cover, size=size)


# --------------------------------------------------------------------------- one trade
@dataclass
class Position:
    s: Setup
    dir: int
    ref: float                      # close of the signal candle; risk and targets are measured from it
    stop: float
    entry: float
    t_in: int                       # open time of the entry candle
    step: int
    fall: float = 0.0               # fast fall: its size in price
    risk: float = 0.0
    best: float = 0.0
    tp1: float | None = None
    tp2: float | None = None
    left: float = 1.0               # share still open
    got: float = 0.0                # R already banked
    bars: int = 0
    kind: str = "SL"                # what the stop is now: SL, TRAIL or ENTRY
    leave: str = ""                 # set at a close: out at the next open, and why
    why: str = ""
    t_out: int = 0
    out: float = 0.0

    def __post_init__(self):
        s, self.risk, self.best = self.s, abs(self.ref - self.stop), self.entry
        d1 = s.tp1R * self.risk or s.tp1_fall * self.fall
        self.tp1 = self.ref + self.dir * d1 if d1 else None
        self.tp2 = self.ref + self.dir * s.tp2_fall * self.fall if s.tp2_fall else None

    def R(self, px): return (px - self.entry) * self.dir / self.risk

    def _close(self, t, px, why):
        self.t_out, self.out, self.why = t, px, why
        return why

    @property
    def gross(self): return self.got + self.left * self.R(self.out)

    @property
    def net(self): return self.gross - COST * self.entry / self.risk

    def on_candle(self, t, o, h, l, c, a1, cover=False) -> list[str]:
        """Feed the next closed candle (the entry candle first). a1 = 1-hour ATR known at its close. Returns what happened."""
        d, ev = self.dir, []
        if self.leave:
            return [self._close(t, o, self.leave)]
        if (l <= self.stop) if d == 1 else (h >= self.stop):
            gap = self.bars > 0 and ((o < self.stop) if d == 1 else (o > self.stop))
            return [self._close(t, o if gap else self.stop, self.kind)]
        self.best = max(self.best, h) if d == 1 else min(self.best, l)
        hit = lambda px: px is not None and ((h >= px) if d == 1 else (l <= px))
        if self.left == 1.0 and hit(self.tp1):
            self.got, self.left = self.s.part * self.R(self.tp1), 1.0 - self.s.part
            ev.append("TP1")
        if hit(self.tp2):
            return ev + [self._close(t, self.tp2, "TP2")]
        if self.s.hold_h and self.bars >= round(self.s.hold_h * HOUR / self.step):
            self.leave = "TIME"
        elif cover and d == -1:
            self.leave = "COVER"
        if self.s.to_entry and self.left < 1.0 and (self.entry - self.stop) * d > 0:
            self.stop, self.kind = self.entry, "ENTRY"
            ev.append("STOP")
        if self.s.trail and np.isfinite(a1):
            x = self.best - d * self.s.trail * a1
            if (x - self.stop) * d > 0:
                self.stop, self.kind = x, "TRAIL"
                ev.append("STOP")
        self.bars += 1
        return ev


# --------------------------------------------------------------------------- backtest of one coin
def backtest(v: Version, chart: dict, first: int = 0, keep_open: bool = False) -> pd.DataFrame:
    """All trades of a version on one coin's candles, one position at a time. keep_open: also return a trade that is still open at the
    end of the data, valued at the last close (why = OPEN)."""
    step = STEP[v.chart]
    r = readings(chart, step); s = signals(v, r)
    n, out = len(chart["c"]), []
    todo = np.flatnonzero(s["dir"] != 0)
    k = np.searchsorted(todo, first)
    while k < len(todo) and todo[k] < n - 1:
        i = todo[k]; j = i + 1; d, stop, e = int(s["dir"][i]), s["stop"][i], chart["o"][j]
        if (e - stop) * d <= 0:                     # opened beyond the stop: no trade
            k = np.searchsorted(todo, j); continue
        su = v.setups[s["which"][i]]
        p = Position(su, d, chart["c"][i], stop, e, int(chart["t"][j]), step, fall_price(r, i))
        while j < n and not p.why:
            p.on_candle(chart["t"][j], chart["o"][j], chart["h"][j], chart["l"][j], chart["c"][j], r["a1"][j], s["cover"][j]); j += 1
        if not p.why:
            if not keep_open:
                break                               # still open at the end of the data
            p._close(int(chart["t"][n - 1]), chart["c"][n - 1], "OPEN")
        out.append(dict(i=i, t=int(chart["t"][i]), setup=su.key, dir=d, ref=p.ref, stop=stop, tp1=p.tp1, tp2=p.tp2, t_in=p.t_in, entry=e,
                        t_out=p.t_out, exit=p.out, why=p.why, hit1=p.left < 1.0, gross=p.gross, net=p.net, size=float(s["size"][i]), riskpct=p.risk / p.ref,
                        fall=r["fall"][i], hold_h=(p.t_out - p.t_in) / HOUR))
        k = np.searchsorted(todo, j - 1)            # a signal at the close of the exit candle may be taken
    return pd.DataFrame(out)


def fall_price(r: dict, i: int) -> float:
    """Size of the 4-hour fall at candle i, in price."""
    k = FALL_H * HOUR // r["step"]
    return float(r["c"][i - k] - r["c"][i]) if i >= k else 0.0
