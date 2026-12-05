"""
Confluence Engine - combined strategy (Python reference implementation of the Pine v6 script).

Timeframe hierarchy:
    4H / Daily -> direction gate   (EMA188, EMA21/50, MACD hist, ADX, daily bias)
    1H         -> context + liquidity levels (1H trend, 1H swing highs/lows)
    15m        -> setup + trigger

Four triggers (each one is a widely taught smart-money / momentum setup):
    A  liquidity sweep -> break of structure -> limit entry in the fair value gap
    D  liquidity sweep -> inverse fair value gap (IFVG) -> market entry
    B  MACD cross below the zero line during a pullback to EMA188 (trend continuation), RVGI agrees
    C  New-York opening-range break, then retest-and-hold
Research options, OFF by default (tested on 2022-2024, not adopted; not in the Pine script):
    E  OTE limit at the 0.618 retracement of the impulse leg              (useE=True)
    F  limit at the first retest of the inverse FVG                       (useF=True)
    close-confirmed swing structure for break-of-structure levels         (structure="close")

Every setup gets a weighted confluence score in [-100, +100] built from 20 components (each in [-1, +1]).
A trade is taken only if: trigger fired, the 4H gate agrees, volatility is not dead, costs are affordable
relative to the stop, and score >= threshold.

NO LOOKAHEAD: swings are confirmed pivots (R bars late); higher-timeframe values come from the last
COMPLETED bar; daily levels are the previous day; signals are evaluated at bar close and orders become
live on the next bar. Inside one bar the stop is always assumed to be hit before the target.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import dataclass, field

# --------------------------------------------------------------------------- parameters
WEIGHTS = dict(
    bias4h=10, bias1h=14, dbias=4,             # direction            (28)
    sweep=10, zone=8, gp=4, pd=4,              # structure/liquidity  (26)
    macd=4, rvgi=4, ema=4, pvt=4, rsi=6,       # momentum             (22)
    vol=4,                                     # volume               (4)
    dpo=3, bb=3,                               # overbought/oversold  (6)
    po3=4, orb=4, kz=6,                        # session / time       (14)
)
assert sum(WEIGHTS.values()) == 100

# quality of a swept liquidity level (previous-day H/L, opening range, Asia, London, 1H swing, 15m swing)
SWQ = dict(pd=1.0, **{"or": 1.0}, asia=0.7, lon=0.7, h1=0.4, m15=0.5)


@dataclass
class Params:
    swingL: int = 3
    swingR: int = 3
    sweepWin: int = 2          # sweep = wick through a level and close back within this many bars
    shiftWin: int = 20         # bars allowed between the sweep and the break of structure / inversion
    zoneExpiry: int = 24       # bars a pending FVG limit order stays alive (24 x 15m = 6h)
    minGapATR: float = 0.10    # minimum FVG height in ATRs
    entryFrac: float = 0.5     # entry inside the FVG: 0 = near edge, 0.5 = midpoint
    slBuf: float = 0.15        # ATR buffer beyond the sweep extreme
    minRiskATR: float = 0.4
    maxRiskATR: float = 3.0
    tp1R: float = 2.0
    tp1Frac: float = 0.5       # fraction closed at TP1 (1.0 = close everything at TP1)
    moveBE: bool = False       # move the stop to break-even once TP1 is hit
    tp2Min: float = 3.0
    tp2Max: float = 5.0
    tp2Default: float = 3.0
    maxBars: int = 96          # time stop (96 x 15m = 24h)
    thr: float = 55.0          # score threshold (chosen on 2022-2024 data only)
    gate: float = 0.20         # 4H bias must be >= gate in the trade direction (only if useGate)
    minVolRank: float = 0.15   # skip dead-volatility regimes (Bollinger-width percent rank)
    maxCostR: float = 0.35     # skip trades whose round-trip cost exceeds this fraction of the risk
    useGate: bool = False      # hard 4H direction gate; off by default (did not help in-sample)
    useA: bool = True
    useB: bool = True
    useC: bool = True
    useD: bool = True
    useE: bool = False         # E: OTE limit at the 0.618 retracement of the displacement leg
    useF: bool = False         # F: inverse-FVG first-retest limit entry
    structure: str = "pivot"   # "pivot" = 3-bar pivots; "close" = close-confirmed swings
    oteLo: float = 0.618
    oteHi: float = 0.786
    cooldownB: int = 12
    orbEndMin: int = 11 * 60 + 30   # ORB retest window ends 11:30 ET
    fee_rt: float = 0.0014     # round-trip cost (fees + slippage) as a fraction of notional
    risk_pct: float = 0.01     # equity risked per trade
    max_lev: float = 5.0
    weights: dict = field(default_factory=lambda: dict(WEIGHTS))


# --------------------------------------------------------------------------- indicator helpers
def ema(s, n): return s.ewm(span=n, adjust=False).mean()
def rma(s, n): return s.ewm(alpha=1.0 / n, adjust=False).mean()
def sma(s, n): return s.rolling(n).mean()


def atr(h, l, c, n=14):
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return rma(tr, n)


def rsi(c, n=14):
    d = c.diff()
    up, dn = rma(d.clip(lower=0), n), rma((-d).clip(lower=0), n)
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def adx(h, l, c, n=14):
    up, dn = h.diff(), -l.diff()
    plus = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=h.index)
    minus = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=h.index)
    a = atr(h, l, c, n)
    pdi, mdi = 100 * rma(plus, n) / a, 100 * rma(minus, n) / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return rma(dx, n)


def macd(c, f=12, s=26, g=9):
    m = ema(c, f) - ema(c, s)
    sg = ema(m, g)
    return m, sg, m - sg


def swma(x):  # symmetric weighted moving average, as Pine's ta.swma
    return (x + 2 * x.shift(1) + 2 * x.shift(2) + x.shift(3)) / 6


def rvgi(o, h, l, c, n=10):
    r = swma(c - o).rolling(n).sum() / swma(h - l).rolling(n).sum()
    return r, swma(r)


def dpo_z(c, n=20, zlen=100):
    """Detrended Price Oscillator (TradingView's non-centred form), normalised by its own stdev."""
    d = c - sma(c, n).shift(n // 2 + 1)
    return d / d.rolling(zlen).std(ddof=0)


def pivots(h: np.ndarray, l: np.ndarray, L: int, R: int):
    """Confirmed pivots. ph[i] = high of the pivot at bar i-R, known at bar i (NaN otherwise). Strict max."""
    n = len(h)
    ph, pl = np.full(n, np.nan), np.full(n, np.nan)
    if n < L + R + 1:
        return ph, pl
    from numpy.lib.stride_tricks import sliding_window_view as swv
    wh, wl = swv(h, L + R + 1), swv(l, L + R + 1)
    is_h = (wh[:, L] == wh.max(1)) & ((wh == wh[:, [L]]).sum(1) == 1)
    is_l = (wl[:, L] == wl.min(1)) & ((wl == wl[:, [L]]).sum(1) == 1)
    idx = np.arange(L + R, n)
    ph[idx[is_h]] = wh[is_h, L]
    pl[idx[is_l]] = wl[is_l, L]
    return ph, pl


def ffill(a: np.ndarray) -> np.ndarray:
    return pd.Series(a).ffill().values


def session_levels(h, l, mod, start, end):
    """High/low of the last COMPLETED session [start, end) (minutes of the New-York day)."""
    n = len(h)
    hi, lo = np.full(n, np.nan), np.full(n, np.nan)
    ch = cl = lh = ll = np.nan
    prev = False
    for i in range(n):
        inn = start <= mod[i] < end
        if inn:
            ch = h[i] if not prev else max(ch, h[i])
            cl = l[i] if not prev else min(cl, l[i])
        elif prev:
            lh, ll = ch, cl
        hi[i], lo[i] = lh, ll
        prev = inn
    return hi, lo


def close_confirmed_swings(o, h, l, c):
    """A swing high only counts once a candle CLOSES below the low of the bullish candle with the
    highest close in the up-leg; a swing low only once a candle closes above the high of the bearish candle
    with the lowest close in the down-leg. Returns forward-filled levels, known at the confirming bar."""
    n = len(c)
    ph, pl = np.full(n, np.nan), np.full(n, np.nan)
    state, ext, anc = 1, 0, -1          # state 1 = up-leg (waiting to confirm a high), -1 = down-leg
    for i in range(1, n):
        if state == 1:
            if h[i] > h[ext]:
                ext = i
            if anc >= 0 and c[i] < l[anc]:
                ph[i] = h[ext]
                st = ext
                ext = st + int(np.argmin(l[st:i + 1]))
                anc = -1
                for k in range(st, i + 1):
                    if c[k] < o[k] and (anc < 0 or c[k] < c[anc]):
                        anc = k
                state = -1
            elif c[i] > o[i] and (anc < 0 or c[i] > c[anc]):
                anc = i
        else:
            if l[i] < l[ext]:
                ext = i
            if anc >= 0 and c[i] > h[anc]:
                pl[i] = l[ext]
                st = ext
                ext = st + int(np.argmax(h[st:i + 1]))
                anc = -1
                for k in range(st, i + 1):
                    if c[k] > o[k] and (anc < 0 or c[k] > c[anc]):
                        anc = k
                state = 1
            elif c[i] < o[i] and (anc < 0 or c[i] < c[anc]):
                anc = i
    return ffill(ph), ffill(pl)


# --------------------------------------------------------------------------- feature build
def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    return df.resample(rule, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


def to_15m(idx, s: pd.Series, shift: int = 1) -> np.ndarray:
    """Align a higher-timeframe series to 15m using the last COMPLETED higher-timeframe bar."""
    return s.shift(shift).reindex(idx, method="ffill").values


def build_features(raw: pd.DataFrame) -> dict:
    """raw: DataFrame with columns time (ms, UTC), open, high, low, close, volume.
    Designed for 15-minute candles; 5-minute and 1-hour candles also work (4H / 1H / daily context is
    resampled from whatever is given, and every bar-count parameter then counts bars of that timeframe)."""
    df = raw.copy()
    df.index = pd.to_datetime(df["time"], unit="ms", utc=True)
    df = df[["open", "high", "low", "close", "volume"]]
    o, h, l, c, v = (df[k] for k in ("open", "high", "low", "close", "volume"))
    idx = df.index
    F: dict = dict(index=idx, o=o.values, h=h.values, l=l.values, c=c.values, v=v.values)

    # --- 15m
    F["atr"] = atr(h, l, c).values
    F["ema7"], F["ema21"], F["ema188"] = ema(c, 7).values, ema(c, 21).values, ema(c, 188).values
    m, sg, hist = macd(c)
    F["macd"], F["macds"], F["hist"] = m.values, sg.values, hist.values
    r, rs = rvgi(o, h, l, c)
    F["rvgi"], F["rvgis"] = r.values, rs.values
    F["dpoz"] = dpo_z(c).values
    pvt = (v * c.pct_change()).fillna(0).cumsum()
    F["pvt"], F["pvts"] = pvt.values, ema(pvt, 21).values
    F["rsi"] = rsi(c).values
    basis, dev = sma(c, 20), 2 * c.rolling(20).std(ddof=0)
    F["bbp"] = ((c - (basis - dev)) / (2 * dev).replace(0, np.nan)).values
    F["bbrank"] = ((2 * dev) / basis).rolling(200).rank(pct=True).values
    F["volr"] = (v / sma(v, 20)).values
    ph, pl = pivots(F["h"], F["l"], 3, 3)
    F["ph15"], F["pl15"] = ffill(ph), ffill(pl)
    F["ph15c"], F["pl15c"] = close_confirmed_swings(F["o"], F["h"], F["l"], F["c"])

    # --- 4H context
    d4 = resample(df, "4h")
    c4, h4, l4 = d4["close"], d4["high"], d4["low"]
    s_adx = ((adx(h4, l4, c4) - 15) / 15).clip(0, 1)
    bias4 = (0.4 * np.sign(c4 - ema(c4, 188)) + 0.3 * np.sign(ema(c4, 21) - ema(c4, 50))
             + 0.3 * np.sign(macd(c4)[2])) * (0.5 + 0.5 * s_adx)
    F["bias4"], F["adx4s"] = to_15m(idx, bias4), to_15m(idx, s_adx)
    F["rng4hi"], F["rng4lo"] = to_15m(idx, h4.rolling(30).max()), to_15m(idx, l4.rolling(30).min())
    F["open4"] = d4["open"].reindex(idx, method="ffill").values       # open of the CURRENT 4H candle

    # --- 1H context
    d1 = resample(df, "1h")
    c1 = d1["close"]
    bias1 = (0.4 * np.sign(ema(c1, 21) - ema(c1, 50)) + 0.3 * np.sign(c1 - ema(c1, 188))
             + 0.3 * np.sign(macd(c1)[2]))
    F["bias1"] = to_15m(idx, bias1)
    ph1, pl1 = pivots(d1["high"].values, d1["low"].values, 3, 3)
    F["ph1h"] = to_15m(idx, pd.Series(ffill(ph1), index=d1.index))
    F["pl1h"] = to_15m(idx, pd.Series(ffill(pl1), index=d1.index))

    # --- daily (UTC days, as TradingView uses for crypto)
    dd = resample(df, "1D")
    F["pdh"], F["pdl"] = to_15m(idx, dd["high"]), to_15m(idx, dd["low"])
    dbias = pd.Series(np.where(dd["close"] > dd["high"].shift(1), 1.0,
                               np.where(dd["close"] < dd["low"].shift(1), -1.0, 0.0)), index=dd.index)
    F["dbias"] = to_15m(idx, dbias)

    # --- New-York clock: opening range (first 15m candle at 09:30 ET), Asia and London ranges
    et = idx.tz_convert("America/New_York")
    mod = (et.hour * 60 + et.minute).values
    date_id = (et.year * 10000 + et.month * 100 + et.day).values
    grp = pd.Series(date_id, index=idx)
    step_min = (idx[1] - idx[0]).total_seconds() / 60 if len(idx) > 1 else 15
    if step_min < 15:      # below 15m the opening range is still the first 15 minutes, usable from 09:45
        is_or = (mod >= 570) & (mod < 585)
        orh = pd.Series(np.where(is_or, h.values, np.nan), index=idx).groupby(grp).cummax().groupby(grp).ffill().values
        orl = pd.Series(np.where(is_or, l.values, np.nan), index=idx).groupby(grp).cummin().groupby(grp).ffill().values
        live = (mod >= 585) & (mod < 960)
    else:                  # 15m: the 09:30 candle. Above 15m no candle opens at 09:30, so setup C never fires
        is_or = mod == 570
        orh = pd.Series(np.where(is_or, h.values, np.nan), index=idx).groupby(grp).ffill().values
        orl = pd.Series(np.where(is_or, l.values, np.nan), index=idx).groupby(grp).ffill().values
        live = (mod >= 570) & (mod < 960)
    F["orh"], F["orl"] = np.where(live, orh, np.nan), np.where(live, orl, np.nan)
    F["mod"], F["date"] = mod, date_id
    F["kz"] = ((mod >= 570) & (mod < 660)).astype(float)               # 09:30-11:00 ET
    F["asiah"], F["asial"] = session_levels(F["h"], F["l"], mod, 1140, 1440)   # 19:00-24:00 ET
    F["lonh"], F["lonl"] = session_levels(F["h"], F["l"], mod, 120, 300)       # 02:00-05:00 ET
    return F


# --------------------------------------------------------------------------- mirrored side view
class Side:
    """The market seen in 'long space'. For shorts every price is negated, so ONE code path serves both."""

    def __init__(self, F: dict, s: int):
        self.s = s
        if s == 1:
            self.O, self.H, self.L, self.C = F["o"], F["h"], F["l"], F["c"]
            self.sw_levels = [(F["pdl"], SWQ["pd"], "pd"), (F["orl"], SWQ["or"], "or"),
                              (F["asial"], SWQ["asia"], "asia"), (F["lonl"], SWQ["lon"], "lon"),
                              (F["pl1h"], SWQ["h1"], "h1"), (F["pl15"], SWQ["m15"], "m15")]
            self.bos = F["ph15"]
            self.tp_levels = [F["pdh"], F["ph1h"], F["asiah"], F["lonh"], F["ph15"]]
        else:
            self.O, self.H, self.L, self.C = -F["o"], -F["l"], -F["h"], -F["c"]
            self.sw_levels = [(-F["pdh"], SWQ["pd"], "pd"), (-F["orh"], SWQ["or"], "or"),
                              (-F["asiah"], SWQ["asia"], "asia"), (-F["lonh"], SWQ["lon"], "lon"),
                              (-F["ph1h"], SWQ["h1"], "h1"), (-F["ph15"], SWQ["m15"], "m15")]
            self.bos = -F["pl15"]
            self.tp_levels = [-F["pdl"], -F["pl1h"], -F["asial"], -F["lonl"], -F["pl15"]]
        self.reset_setup()
        self.last_B = -10 ** 9
        self.bf_top = self.bf_bot = np.nan      # most recent opposing ("bearish" in long space) FVG
        self.bf_bar = -1

    def reset_setup(self):
        self.sw_bar = -1          # bar of the liquidity sweep
        self.sw_ext = np.nan      # sweep extreme (stop anchor)
        self.sw_q = 0.0           # quality of the swept level
        self.sw_name = ""         # which level was swept (highest quality one)
        self.sw_bos = np.nan      # swing level whose break confirms the shift
        self.shift_bar = -1
        self.zone = None
        self.leg_hi = np.nan
        self.d_done = False


def clip(x, a=-1.0, b=1.0):
    return a if x < a else b if x > b else x


def calc_tp2(tpv, s, px, risk, p: Params):
    """TP2 = nearest opposing liquidity at least tp2Min R away (capped at tp2Max R), else tp2Default R."""
    lp = s * px
    best = None
    for tv in tpv:
        if np.isfinite(tv) and tv >= lp + p.tp2Min * risk:
            best = tv if best is None else min(best, tv)
    r = (best - lp) / risk if best is not None else p.tp2Default
    return px + s * min(r, p.tp2Max) * risk


# --------------------------------------------------------------------------- scoring
def components(F, i, s, entry_ls, sw_q, zone, orb_state, leg_lo, leg_hi):
    """Direction-aligned components in [-1, 1]; positive supports a trade in direction s.
    entry_ls / leg_lo / leg_hi are in long space (entry_ls None -> the close is used)."""
    c_ = F["c"][i]
    px = s * entry_ls if entry_ls is not None else c_
    out = {}
    out["bias4h"] = clip(s * F["bias4"][i])
    out["bias1h"] = clip(s * F["bias1"][i])
    out["dbias"] = s * F["dbias"][i]
    out["sweep"] = sw_q
    out["zone"] = (0.6 * clip(zone["gapATR"] / 0.8, 0, 1) + 0.4 * (1.0 if zone["ob"] else 0.0)) if zone else 0.0
    gp = 0.0
    if entry_ls is not None and np.isfinite(leg_lo) and np.isfinite(leg_hi) and leg_hi > leg_lo:
        r = (leg_hi - entry_ls) / (leg_hi - leg_lo)
        gp = 1.0 if 0.5 <= r <= 0.79 else 0.5 if (0.382 <= r < 0.5 or 0.79 < r <= 0.9) else 0.0
    out["gp"] = gp
    hi4, lo4 = F["rng4hi"][i], F["rng4lo"][i]
    out["pd"] = clip(s * (0.5 - (px - lo4) / (hi4 - lo4)) * 2) if (np.isfinite(hi4) and hi4 > lo4) else 0.0
    sh, sh1 = s * F["hist"][i], s * F["hist"][i - 1]
    out["macd"] = 1.0 if (sh > 0 and sh > sh1) else 0.5 if (sh <= 0 and sh > sh1) else -0.5 if sh > 0 else -1.0
    out["rvgi"] = float(s * np.sign(F["rvgi"][i] - F["rvgis"][i]))
    out["ema"] = 0.5 * s * (np.sign(F["ema7"][i] - F["ema21"][i]) + np.sign(c_ - F["ema21"][i]))
    out["pvt"] = float(s * np.sign(F["pvt"][i] - F["pvts"][i]))
    out["vol"] = clip(max(F["volr"][i], F["volr"][i - 1]) - 1.0)
    out["dpo"] = clip(-s * F["dpoz"][i] / 2.0)
    out["rsi"] = clip(s * (F["rsi"][i] - 50) / 20)          # momentum reading (above/below 50)
    bbp = F["bbp"][i]
    out["bb"] = clip((0.5 - bbp) * 2) if s == 1 else clip((bbp - 0.5) * 2)
    out["po3"] = float(s * np.sign(F["open4"][i] - px))
    out["orb"] = float(s * orb_state)
    out["kz"] = F["kz"][i]
    for k, v in out.items():
        if not np.isfinite(v):
            out[k] = 0.0
    return out


def score_of(comp: dict, W: dict) -> float:
    return float(sum(W[k] * comp[k] for k in W))


# --------------------------------------------------------------------------- 1. setup detection
WARMUP = 4000   # bars (~42 days of 15m) so that the 4H EMA188 etc. have settled


def detect(F: dict, p: Params = Params(), warmup: int | None = None) -> list[dict]:
    """Walk the bars once and emit EVERY setup of every trigger (no filters, no position logic).
    warmup: first bar examined (default WARMUP, sized for 15m; pass ~42 days of bars on other timeframes)."""
    n = len(F["c"])
    if (p.swingL, p.swingR) != (3, 3):
        ph, pl = pivots(F["h"], F["l"], p.swingL, p.swingR)
        F = dict(F); F["ph15"], F["pl15"] = ffill(ph), ffill(pl)
    if p.structure == "close":
        F = dict(F); F["ph15"], F["pl15"] = F["ph15c"], F["pl15c"]
    sides = {1: Side(F, 1), -1: Side(F, -1)}
    c, atr_ = F["c"], F["atr"]
    W = p.weights
    out: list[dict] = []
    orb_state, orb_date = 0, -1
    orb_break = {1: -1, -1: -1}; orb_done = {1: False, -1: False}

    def emit(trig, i, s, kind, entry_ls, sl_ls, S, zone, leg_lo, leg_hi, exp=None, **extra):
        lim = kind in ("limit", "ote")
        comp = components(F, i, s, entry_ls if lim else None, S.sw_q if S.sw_bar >= 0 else 0.0,
                          zone, orb_state, leg_lo, leg_hi)
        out.append(dict(**extra, trig=trig, i=i, dir=s, kind=kind, px=(s * entry_ls if lim else np.nan),
                        sl=s * sl_ls, exp=exp if exp is not None else i + 1, tpv=[t[i] for t in S.tp_levels],
                        score=score_of(comp, W), gate_ok=bool(s * F["bias4"][i] >= p.gate),
                        vol_ok=bool(F["bbrank"][i] >= p.minVolRank), atr=atr_[i], comp=comp,
                        sw=S.sw_name if S.sw_bar >= 0 else ""))

    for i in range(WARMUP if warmup is None else warmup, n):
        if F["date"][i] != orb_date:                                   # new New-York calendar day
            orb_date, orb_state = F["date"][i], 0
            orb_break = {1: -1, -1: -1}; orb_done = {1: False, -1: False}
        a = atr_[i]
        if not (np.isfinite(a) and np.isfinite(F["bias4"][i]) and np.isfinite(F["bbrank"][i])):
            continue
        if np.isfinite(F["orh"][i]):
            if c[i] > F["orh"][i]:
                orb_state = 1
                if orb_break[1] < 0: orb_break[1] = i
            elif c[i] < F["orl"][i]:
                orb_state = -1
                if orb_break[-1] < 0: orb_break[-1] = i

        for s in (1, -1):
            S = sides[s]
            LO, HI, CL, OP = S.L, S.H, S.C, S.O

            # -- opposing FVG bookkeeping (for the IFVG trigger): gap between HI[i] and LO[i-2]
            if LO[i - 2] - HI[i] > p.minGapATR * a:
                S.bf_bot, S.bf_top, S.bf_bar = HI[i], LO[i - 2], i

            # -- (a) liquidity sweep: wick through a level, close back above it within sweepWin bars
            w = p.sweepWin
            wlo = min(LO[i - w + 1:i + 1])
            swept_q, swept_name = 0.0, ""
            for arr, q, nm in S.sw_levels:
                v = arr[i - w]
                if np.isfinite(v) and wlo < v < CL[i] and q > swept_q:
                    swept_q, swept_name = q, nm
            if swept_q > 0 and np.isfinite(S.bos[i]) and S.bos[i] > CL[i] + 0.25 * a:
                active = S.sw_bar >= 0 and S.shift_bar < 0 and i - S.sw_bar <= p.shiftWin
                done = S.shift_bar >= 0 and i - S.shift_bar <= p.zoneExpiry
                if active:                                              # same event: merge
                    if swept_q > S.sw_q:
                        S.sw_q, S.sw_name = swept_q, swept_name
                    S.sw_ext = min(S.sw_ext, wlo)
                elif not done:
                    S.reset_setup()
                    S.sw_bar, S.sw_q, S.sw_ext, S.sw_bos, S.sw_name = i, swept_q, wlo, S.bos[i], swept_name

            # -- (b) after a sweep: inversion of the opposing FVG (D) and/or break of structure + FVG (A)
            if S.sw_bar >= 0:
                if CL[i] < S.sw_ext or i - S.sw_bar > p.shiftWin + p.zoneExpiry:
                    S.reset_setup()
                elif S.shift_bar < 0:
                    if i - S.sw_bar > p.shiftWin:
                        S.reset_setup()
                    else:
                        if i > S.sw_bar:
                            S.sw_ext = min(S.sw_ext, LO[i])
                        # Trigger D: close through the most recent opposing FVG (it becomes an IFVG)
                        if ((p.useD or p.useF) and not S.d_done and i > S.sw_bar and S.bf_bar >= 0
                                and i - S.bf_bar <= 30 and S.bf_bar <= i - 1
                                and CL[i] > S.bf_top and CL[i - 1] <= S.bf_top):
                            S.d_done = True
                            z = dict(gapATR=(S.bf_top - S.bf_bot) / a, ob=False)
                            if p.useD:
                                emit("D", i, s, "market", None, S.sw_ext - p.slBuf * a, S, z, np.nan, np.nan)
                            if p.useF:   # wait for the first retest of the inverted gap
                                emit("F", i, s, "limit", S.bf_top, S.bf_bot - p.slBuf * a, S, z, np.nan, np.nan,
                                     exp=i + p.zoneExpiry)
                        # Trigger A: break of structure with an FVG left by the displacement
                        if i > S.sw_bar and CL[i] > S.sw_bos:
                            S.shift_bar = i
                            S.leg_hi = max(HI[S.sw_bar:i + 1])
                            for k in range(i, S.sw_bar, -1):
                                gap = LO[k] - HI[k - 2]
                                if gap > p.minGapATR * a and CL[k - 1] > OP[k - 1]:
                                    ob = False
                                    for j in range(k - 2, k - 6, -1):   # last down candle before the impulse
                                        if CL[j] < OP[j]:
                                            ob = LO[j] < LO[j - 1]       # ...that took the prior candle's low
                                            break
                                    S.zone = dict(bottom=HI[k - 2], top=LO[k], gapATR=gap / a, ob=ob)
                                    break
                            if S.zone is None:
                                S.reset_setup()
                            else:
                                z = S.zone
                                if p.useA:
                                    entry = z["bottom"] + p.entryFrac * (z["top"] - z["bottom"])
                                    if entry < CL[i]:
                                        emit("A", i, s, "limit", entry, S.sw_ext - p.slBuf * a, S, z, S.sw_ext,
                                             S.leg_hi, exp=i + p.zoneExpiry)
                                if p.useE:   # OTE 0.618-0.786 of the leg, overlapping the FVG
                                    rng = S.leg_hi - S.sw_ext
                                    e618 = S.leg_hi - p.oteLo * rng
                                    e786 = S.leg_hi - p.oteHi * rng
                                    if rng > 0 and e618 < CL[i]:
                                        emit("E", i, s, "ote", e618, e786 - p.slBuf * a, S, z, S.sw_ext, S.leg_hi,
                                             exp=i + p.zoneExpiry, ote_lo=S.sw_ext, ote_hi=S.leg_hi,
                                             zbot=z["bottom"], ztop=z["top"])

            # -- Trigger B: MACD cross below the zero line in a pullback to EMA188; trend and RVGI agree
            if p.useB and i - S.last_B >= p.cooldownB:
                m0, m1, g0, g1 = F["macd"][i], F["macd"][i - 1], F["macds"][i], F["macds"][i - 1]
                if s * (m0 - g0) > 0 and s * (m1 - g1) <= 0 and s * m0 < 0:
                    e188 = s * F["ema188"][i]
                    lowest = min(LO[i - 9:i + 1])
                    if (CL[i] > e188 and F["adx4s"][i] > 0.3 and lowest <= e188 + 0.5 * a
                            and s * (F["rvgi"][i] - F["rvgis"][i]) > 0):
                        S.last_B = i
                        emit("B", i, s, "market", None, min(lowest, e188) - 0.1 * a, S, None, np.nan, np.nan)

            # -- Trigger C: opening-range break, then retest-and-hold
            if (p.useC and np.isfinite(F["orh"][i]) and not orb_done[s]
                    and 585 < F["mod"][i] <= p.orbEndMin and 0 <= orb_break[s] < i):
                lv = s * (F["orh"][i] if s == 1 else F["orl"][i])
                if LO[i] <= lv + 0.05 * a and CL[i] > lv and CL[i] > OP[i]:
                    orb_done[s] = True
                    emit("C", i, s, "market", None, LO[i] - 0.1 * a, S, None, np.nan, np.nan)
    return out


# --------------------------------------------------------------------------- 2. simulate one setup
def _run_exits(F, p, r, s, fi, e, sl, risk, rf, tp1, tp2, frac, tp_in_fill_bar, sl0):
    """Manage a filled position from bar fi. R is in units of the planned risk."""
    h, l, c = F["h"], F["l"], F["c"]
    n = len(c)
    R = lambda px: (px - e) * s / risk
    stage, realR, rem, why, xi, xR = 0, 0.0, 1.0, None, n - 1, None
    for j in range(fi, n):
        sl_hit = (l[j] <= sl) if s == 1 else (h[j] >= sl)
        can_tp = tp_in_fill_bar or j > fi        # a limit fill and a target in the same bar is not credited
        if stage == 0:
            if sl_hit:
                why, xi, xR = "SL", j, R(sl); break
            if can_tp and ((h[j] >= tp1) if s == 1 else (l[j] <= tp1)):
                realR += frac * R(tp1); rem = 1 - frac; stage = 1
                if rem <= 1e-12:
                    why, xi, xR = "TP1", j, 0.0; break
                if p.moveBE:
                    sl = e
                    if (l[j] <= e) if s == 1 else (h[j] >= e):
                        why, xi, xR = "TP1+BE", j, 0.0; break
        else:
            if sl_hit:
                why, xi, xR = ("BE" if p.moveBE else "SL2"), j, R(sl); break
            if (h[j] >= tp2) if s == 1 else (l[j] <= tp2):
                why, xi, xR = "TP2", j, R(tp2); break
        if j - fi >= p.maxBars:
            why, xi, xR = "TIME", j, R(c[j]); break
    if why is None:
        why, xi, xR = "EOD", n - 1, R(c[n - 1])
    gross = realR + rem * xR
    net = gross - p.fee_rt * e / risk
    lev_scale = min(1.0, p.max_lev * rf / p.risk_pct)
    r.update(filled=True, fill_i=fi, res_i=xi, entry=e, risk=risk, riskpct=rf, sl0=sl0, tp1=tp1, tp2=tp2,
             gross_R=gross, R=net, ret=p.risk_pct * lev_scale * net, why=why, bars=xi - fi, tp1hit=stage >= 1)
    return r


def _simulate_ote(F, st, p, r):
    """Trigger E. A limit at the 0.618 retracement of the displacement leg, re-priced every bar
    while the leg extends (from data up to the previous bar) and live only while the 0.618-0.786 band
    overlaps the FVG and the risk/cost checks pass. Stop beyond 0.786; single target at the leg extreme."""
    o, h, l = F["o"], F["h"], F["l"]
    n = len(F["c"])
    s, i, a = st["dir"], st["i"], st["atr"]
    HI, LO, OP = (h, l, o) if s == 1 else (-l, -h, -o)
    leg_lo, leg_hi, zb, zt = st["ote_lo"], st["ote_hi"], st["zbot"], st["ztop"]
    r["pre_ok"] = True
    last = min(st["exp"], n - 1)
    for j in range(i + 1, last + 1):
        rng = leg_hi - leg_lo
        e618, e786 = leg_hi - p.oteLo * rng, leg_hi - p.oteHi * rng
        slv = e786 - p.slBuf * a
        risk = e618 - slv
        ref = s * e618
        live = (zb <= e618 and zt >= e786 and ref > 0 and p.minRiskATR * a <= risk <= p.maxRiskATR * a
                and p.fee_rt / (risk / ref) <= p.maxCostR)
        if live and LO[j] <= e618:
            e_ls = min(e618, OP[j])
            if e_ls <= slv:
                r["res_i"] = j
                return r
            return _run_exits(F, p, r, s, j, s * e_ls, s * slv, risk, risk / ref, s * leg_hi, s * leg_hi, 1.0,
                              False, s * slv)
        if LO[j] <= e786:                  # price ran through the band with no live order: setup is over
            r["res_i"] = j
            return r
        leg_hi = max(leg_hi, HI[j])
    r["res_i"] = last
    return r


def simulate(F: dict, st: dict, p: Params) -> dict:
    """Outcome of one setup traded in isolation (returns a copy of st with result fields).

    Order levels (stop, TP1, TP2, position size) are fixed when the order is placed, from the limit price
    (triggers A, F) or from the signal bar's close (market triggers) - exactly what the Pine script can know.
    Trigger E re-prices its limit each bar (see _simulate_ote).
    pre_ok=False -> the order is never placed (risk outside bounds, or costs too large relative to risk).
    filled=False -> the order was placed but never became a trade. res_i = bar at which it was resolved.
    R is measured in units of the planned risk, so it maps 1:1 to account return at fixed-% risk sizing."""
    o, h, l, c = F["o"], F["h"], F["l"], F["c"]
    n = len(c)
    s, i, a = st["dir"], st["i"], st["atr"]
    r = dict(st); r.update(filled=False, pre_ok=False, res_i=i + 1)
    if i + 1 >= n:
        return r
    if st["kind"] == "ote":
        return _simulate_ote(F, st, p, r)
    limit = st["kind"] == "limit"
    ref = st["px"] if limit else c[i]
    sl = st["sl"]
    risk = (ref - sl) * s
    rf = risk / ref if ref > 0 else 0.0
    if not (p.minRiskATR * a <= risk <= p.maxRiskATR * a) or rf <= 0 or p.fee_rt / rf > p.maxCostR:
        return r
    r["pre_ok"] = True
    tp1 = ref + s * p.tp1R * risk
    tp2 = calc_tp2(st["tpv"], s, ref, risk, p)
    if limit:
        fi, e = -1, ref
        for j in range(i + 1, min(st["exp"], n - 1) + 1):
            if (l[j] <= e) if s == 1 else (h[j] >= e):
                fi = j
                e = min(e, o[j]) if s == 1 else max(e, o[j])
                break
        if fi < 0:
            r["res_i"] = min(st["exp"], n - 1)
            return r
    else:
        fi, e = i + 1, o[i + 1]
    if (e - sl) * s <= 0:                       # gapped through the stop before entry: no trade
        r["res_i"] = fi
        return r
    return _run_exits(F, p, r, s, fi, e, sl, risk, rf, tp1, tp2, p.tp1Frac, not limit, st["sl"])


# --------------------------------------------------------------------------- 3. portfolio pass
def accept(st: dict, p: Params) -> bool:
    if not {"A": p.useA, "B": p.useB, "C": p.useC, "D": p.useD, "E": p.useE, "F": p.useF}[st["trig"]]:
        return False
    return (st["pre_ok"] and (st["gate_ok"] or not p.useGate) and st["vol_ok"] and st["score"] >= p.thr)


def portfolio(sims: list[dict], p: Params, lo: int = 0, hi: int = 10 ** 12) -> list[dict]:
    """One live order/position at a time: a setup is taken only when nothing is pending or open."""
    trades, free_at = [], -1
    for st in sims:                      # sims are in chronological order of the signal bar
        if not (lo <= st["i"] < hi) or st["i"] < free_at or not accept(st, p):
            continue
        free_at = st["res_i"]
        if st["filled"]:
            trades.append(st)
    return trades


def run(F: dict, p: Params = Params(), lo: int = 0, hi: int = 10 ** 12):
    sims = [simulate(F, st, p) for st in detect(F, p)]
    return portfolio(sims, p, lo, hi), sims


# --------------------------------------------------------------------------- stats
def stats(trades: list[dict], years: float) -> dict:
    if not trades:
        return dict(n=0)
    R = np.array([t["R"] for t in trades]); ret = np.array([t["ret"] for t in trades])
    eq = np.cumprod(1 + ret)
    dd = float((1 - eq / np.maximum.accumulate(eq)).max())
    wins, losses = R[R > 0], R[R <= 0]
    return dict(n=len(R), per_year=round(len(R) / years, 1), win_rate=round(float((R > 0).mean()) * 100, 1),
                avg_R=round(float(R.mean()), 3), gross_avg_R=round(float(np.mean([t["gross_R"] for t in trades])), 3),
                profit_factor=round(float(wins.sum() / -losses.sum()), 2) if losses.sum() < 0 else float("inf"),
                total_R=round(float(R.sum()), 1), ret_pct=round(float(eq[-1] - 1) * 100, 1),
                max_dd_pct=round(dd * 100, 1),
                t_stat=round(float(R.mean() / (R.std(ddof=1) / np.sqrt(len(R)))), 2) if len(R) > 2 else 0.0)
