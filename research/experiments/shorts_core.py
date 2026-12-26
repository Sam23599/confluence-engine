"""Shared parts of the "shorts" study: can the short side of the trend rules be made to pay? Discovery data, 1h candles.

    python shorts_core.py        checks this bench against evaluate.py (same trades, same results)

A variant is: one of the four trend rules (candidates.py) or random entries, one side, an optional filter that must hold on
the signal candle, an optional early-exit condition, and changed exits. Everything is read at the close of the candle and
filled at the next open. Daily and 4h readings come from the last candle of that timeframe that had closed before the
current one began (TradingView timing). Trades are judged after keeping one position at a time per coin.

Readings per candle (arrays, one value per 1h candle)
    DA      14-day ATR of the daily candles            A1      14-candle ATR of the 1h candles
    fall4   close 4 hours ago minus close, in DA       fall24  the same over 24 hours
    d, h4   own daily / 4h trend, +1 up, -1 down, 0 mixed (close and EMA20 against EMA50, close against EMA200)
    bd, bh4 the same for Bitcoin                        p30     place in the 30-day range, 0 = low, 1 = high
    rs7, rs30  own change over 7 / 30 days minus Bitcoin's change (log)
"""
import os, sys, tempfile
from dataclasses import replace
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, candidates as C

FAMILY = "shorts"
TMP = os.path.join(tempfile.gettempdir(), "shorts_bars"); os.makedirs(TMP, exist_ok=True)
T0, T1, CUT = (int(pd.Timestamp(d, tz="UTC").timestamp() * 1000) for d in ("2020-01-01", "2025-01-01", "2023-01-01"))
RULES = dict(breakout=C.breakout, pullback=C.deep_pullback, score=C.score_flip, break120=C.breakout120)


def bars(sym, tf="1h"):
    """Discovery candles of one coin, kept in the temporary folder after the first use."""
    p = os.path.join(TMP, f"{sym}_{tf}.npz")
    if not os.path.exists(p):
        b = lab.bars(sym, tf); np.savez(p, **{k: b[k] for k in "tohlcv"})
    z = np.load(p); b = {k: z[k] for k in "tohlcv"}
    b["sym"], b["tf"], b["step"] = sym, tf, lab.STEP[tf]
    return b


def readings(b, btc):
    c = b["c"]; h = 3_600_000 // b["step"]
    j = np.clip(np.searchsorted(btc["t"], b["t"], side="right") - 1, 0, len(btc["t"]) - 1)
    lr = lambda x, k: np.log(x / lab.shift(x, k * h))
    R = dict(DA=C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), A1=C.atr1h(b), d=C.ind(b, "1d", C.daily_up), h4=C.ind(b, "4h", C.tr4),
             bd=C.ind(btc, "1d", C.daily_up)[j], bh4=C.ind(btc, "4h", C.tr4)[j], p30=C.place30(b),
             rs7=lr(c, 168) - lr(btc["c"], 168)[j], rs30=lr(c, 720) - lr(btc["c"], 720)[j])
    for k in (4, 24):
        R[f"fall{k}"] = (lab.shift(c, k * h) - c) / R["DA"]
    lo = max(lab.WARMUP[b["tf"]], int(np.searchsorted(b["t"], T0)))
    R["ok"] = (np.arange(len(c)) >= lo) & (b["t"] < T1)
    k = R["ok"]; R["mu"] = np.log(c[k][-1] / c[k][0]) / k.sum() * h              # the coin's average drift per hour
    return R


class Bench:
    def __init__(self, tf="1h", coins=lab.MAJORS, rules=RULES):
        btc = bars("BTCUSDT", tf); self.tf = tf
        self.B = {s: bars(s, tf) for s in coins}
        self.R = {s: readings(self.B[s], btc) for s in coins}
        self.S = {}
        for n, f in rules.items():
            for side in ("long", "short"):
                self.S[n, side] = {s: f(self.B[s], btc, side=side) for s in coins}

    def signals(self, rule, side, filt=None):
        """{coin: signals} inside the test years, after the filter. filt gets the readings and returns True/False per candle."""
        out = {}
        for s, (ev, *_ ) in self.S[rule, side].items():
            m = self.R[s]["ok"] if filt is None else self.R[s]["ok"] & filt(self.R[s])
            out[s] = ev[m[ev.i.to_numpy()]]
        return out

    def random(self, d, filt, per_day=3.0, seed=1):
        """{coin: random candles} where the filter holds, all in direction d."""
        out = {}
        for s, b in self.B.items():
            r = np.random.default_rng(1000 * seed + sum(map(ord, s))).random(len(b["c"])) < per_day * b["step"] / 86_400_000
            R = self.R[s]; m = r & R["ok"] & np.isfinite(R["A1"])
            if filt is not None: m &= filt(R)
            i = np.flatnonzero(m); out[s] = pd.DataFrame(dict(i=i, dir=np.full(len(i), d)))
        return out

    def run(self, sig, base, side, stop=None, cover=None, unit="A1", keep_all=False, **x):
        """Trade the signals with the exits of rule `base`, changed by x. cover: readings -> True on candles after whose close
        the position is closed (next open). unit: ATR series for the trail. stop: first stop in 1h ATRs."""
        d, out = (1 if side == "long" else -1), []
        for s, ev in sig.items():
            if not len(ev): continue
            b, R = self.B[s], self.R[s]; _, X, A, *lv = self.S[base, side][s]; X = replace(X, **x)
            ev = ev.copy()
            if stop is not None or "sl" not in ev:
                ev["sl"] = b["c"][ev.i] - d * (stop or STOPS[base]) * A[ev.i]
            leave = lv[0].copy() if lv else np.zeros(len(b["c"]), np.int8)
            if cover is not None: leave[cover(R)] = 2
            t = lab.simulate(b, ev, X, A if unit == "A1" else R[unit], leave)
            t["drift"] = -d * R["mu"] * t.hold_h / t.riskpct                       # what the coin's average drift cost, in R
            out.append(t)
        t = pd.concat(out, ignore_index=True)
        return t if keep_all else lab.one_at_a_time(t)


STOPS = dict(breakout=3.0, pullback=3.0, score=5.0, break120=4.0)


def closed(t): return t[t.filled & (t.why != "END")]


def extras(t):
    """Halves, result without the best 5 weeks, result plus the coin's drift, R per year and coin."""
    f = closed(t); m = lambda x: float(x.net.mean()) if len(x) else np.nan
    w = f.groupby(f.t // lab.WEEK).net.sum().sort_values()
    return dict(h1=m(f[f.t < CUT]), h2=m(f[f.t >= CUT]), no5=m(f[~(f.t // lab.WEEK).isin(w.index[-5:])]),
                nodrift=float((f.net + f.drift).mean()) if "drift" in f else np.nan, risk=float(100 * f.riskpct.median()))


def show(name, t, params=None, quiet=False):
    """Log the variant and print it on one line."""
    s = lab.trial(FAMILY, name, t, params, quiet=True)
    if s["n"] < 5:
        print(f"{name:52s} n={s['n']} too few"); return s
    s.update(extras(t))
    if not quiet:
        y = " ".join(f"{v:+.2f}" for v in s["by_year"].values())
        print(f"{name:52s} n={s['n']:5d} {s['per_year']:4.0f}/y win={s['win']:4.1f} net={s['net']:+.3f} [{s['lo']:+.2f},{s['hi']:+.2f}] t={s['t']:+.1f} "
              f"PF={s['pf']:.2f} hold={s['hold_h']:3.0f}h | {s['h1']:+.2f} {s['h2']:+.2f} | yrs {y} | -5wk {s['no5']:+.2f} | +drift {s['nodrift']:+.2f} | "
              f"coins {s['coins_pos']}/{s['coins']}", flush=True)
    return s


if __name__ == "__main__":
    import evaluate
    B = Bench()
    for n, f in RULES.items():
        for side in ("long", "short"):
            a = B.run(B.signals(n, side), n, side)
            e = pd.concat([evaluate._one((f, s, "1h", "discovery", T0, T1, dict(side=side))) for s in lab.MAJORS], ignore_index=True)
            z = a.merge(e, on=["sym", "i"], how="outer", suffixes=("", "_e"), indicator=True)             # row order differs, so match on coin and candle
            assert (z._merge == "both").all() and np.allclose(z.net, z.net_e, equal_nan=True) and (z.exit_i == z.exit_i_e).all(), (n, side, len(a), len(e))
            show(f"base {n} {side}", a, dict(rule=n, side=side))
    print("same trades as evaluate.py")
