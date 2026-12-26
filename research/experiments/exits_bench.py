"""Shared code for the "exits" family: three fixed entry sets and one simulator that covers every exit plan tested.

    python exits_bench.py          checks the simulator against lab.simulate (same trades, same results)

Entry sets (the entry never changes while exits are compared)
    trend    close beyond the high/low of the previous 120 candles, in the direction of the 4h trend (tr_4h beyond +-0.9),
             first such close only (the candle before had not closed beyond its own 120-candle extreme)
    random   random candle, random direction
    v1       every v1 setup taken in the direction of the 4h trend, with v1's own checks on stop size and cost

Order of checks inside a candle: exit ordered at the previous close (filled at this open), stop, first target, second
target, time stop at the close, then close-based exits and stop moves for the next candle.
"""
import os, sys
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd
import numba as nb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

FAMILY = "exits"
WHY = ["none", "SL", "TP1", "TP2", "TIME", "TRAIL", "BE", "END", "SIGNAL"]


@dataclass(frozen=True)
class Plan:
    stop: float = 3.0      # first stop, in ATRs from the signal close (0 = the setup's own stop)
    unit: str = "chart"    # which 14-candle ATR stop and trail are measured in: chart, 1h or 4h (last closed candle)
    trail: float = 0.0     # stop follows the best price since entry at this many ATRs (0 = no trail)
    start: float = 0.0     # the trail starts once price has gone this many R in favour
    frozen: bool = False   # True = trail width uses the ATR of the signal candle instead of the current one
    tp1: float = 0.0       # first target in R (0 = none)
    f1: float = 0.5        # share of the position closed there
    tp2: float = 0.0       # second target in R (0 = none, -1 = v1's liquidity target)
    f2: float = 1.0        # share of the position closed there (whatever is left keeps running)
    be: float = 0.0        # stop moves to the entry price once price has gone this many R in favour
    ema: int = 0           # leave at the next open after a close beyond this EMA (chart candles)
    don: int = 0           # leave at the next open after a close beyond the opposite extreme of the last `don` candles
    days: float = 0.0      # leave at the close after this many days


@nb.njit(cache=True)
def _run(o, h, l, c, ta, xl, xs, I, D, PX, SL, EXP, TP2, tp1R, f1, f2, max_bars, beR, trailR, k, frozen, cost):
    n, m = len(c), len(I)
    out = np.full((m, 11), np.nan)          # fill_i, exit_i, entry, risk, gross, net, why, mfe, mae, stage, riskpct
    for q in range(m):
        i, d, sl0 = I[q], D[q], SL[q]
        lim = not np.isnan(PX[q])
        ref = PX[q] if lim else c[i]
        risk = (ref - sl0) * d
        out[q, 0] = -1; out[q, 6] = 0; out[q, 1] = i + 1
        if not risk > 0 or i + 1 >= n:
            continue
        out[q, 3] = risk; out[q, 10] = risk / ref
        fi, e = i + 1, o[i + 1]
        if lim:
            fi, last = -1, min(i + EXP[q], n - 1)
            for j in range(i + 1, last + 1):
                if (l[j] <= ref) if d == 1 else (h[j] >= ref):
                    fi = j
                    e = min(ref, o[j]) if d == 1 else max(ref, o[j])
                    break
            if fi < 0:
                out[q, 1] = last
                continue
        if (e - sl0) * d <= 0:
            out[q, 1] = fi
            continue
        sl, real, rem, why, xi, xp, tag, stage = sl0, 0.0, 1.0, 0, n - 1, np.nan, 1, 0
        best = worst = e
        tp1 = ref + d * tp1R * risk if tp1R > 0 else np.nan
        tp2 = ref + d * TP2[q] * risk if TP2[q] > 0 else np.nan
        done1, done2, leave = np.isnan(tp1), np.isnan(tp2), False
        for j in range(fi, n):
            if leave:
                why, xi, xp = 8, j, o[j]
                break
            if (l[j] <= sl) if d == 1 else (h[j] >= sl):
                xp = sl
                if j > fi and ((o[j] < sl) if d == 1 else (o[j] > sl)):
                    xp = o[j]
                why, xi = tag, j
                worst = min(worst, xp) if d == 1 else max(worst, xp)
                break
            can = (not lim) or j > fi
            if can:
                best = max(best, h[j]) if d == 1 else min(best, l[j])
            worst = min(worst, l[j]) if d == 1 else max(worst, h[j])
            if can and not done1 and ((h[j] >= tp1) if d == 1 else (l[j] <= tp1)):
                real += f1 * (tp1 - e) * d / risk; rem -= f1; done1 = True; stage = 1
                if rem <= 1e-9:
                    rem, why, xi, xp = 0.0, 2, j, tp1
                    break
            if can and not done2 and ((h[j] >= tp2) if d == 1 else (l[j] <= tp2)):
                part = min(rem, f2)
                real += part * (tp2 - e) * d / risk; rem -= part; done2 = True; stage = 2
                if rem <= 1e-9:
                    rem, why, xi, xp = 0.0, 3, j, tp2
                    break
            if max_bars > 0 and j - fi >= max_bars:
                why, xi, xp = 4, j, c[j]
                break
            leave = xl[j] if d == 1 else xs[j]
            gain = (best - e) * d / risk
            if beR > 0 and gain >= beR and (e - sl) * d > 0:
                sl, tag = e, 6
            w = ta[i] if frozen else ta[j]
            if k > 0 and gain >= trailR and not np.isnan(w):
                ts = best - d * k * w
                if (ts - sl) * d > 0:
                    sl, tag = ts, 5
        if why == 0:
            why, xi, xp = 7, n - 1, c[n - 1]
        gross = real + rem * (xp - e) * d / risk
        out[q, 0], out[q, 1], out[q, 2] = fi, xi, e
        out[q, 4], out[q, 5], out[q, 6] = gross, gross - cost * e / risk, why
        out[q, 7], out[q, 8], out[q, 9] = (best - e) * d / risk, (worst - e) * d / risk, stage
    return out


class Coin:
    """Candles, ATRs and the entries of one coin on one chart. Everything is known at the candle close."""

    def __init__(self, sym, tf):
        self.sym, self.tf, self.b = sym, tf, lab.bars(sym, tf)
        for k in ("v", "qv", "n", "tb"):                      # not needed here, keeps memory low
            self.b.pop(k)
        d = feats.load(sym, tf, columns=["atr", "atr_1h", "atr_4h", "tr_4h"])
        self.atr = {"chart": d["atr"].to_numpy(float), "1h": d["atr_1h"].to_numpy(float), "4h": d["atr_4h"].to_numpy(float)}
        self.tr4 = d["tr_4h"].to_numpy(float)
        self.lo = max(lab.WARMUP[tf], int(np.searchsorted(self.b["t"], lab.START)))
        self._ema, self._don = {}, {}

    def entries(self, kind, look=120, seed=7, n=None):
        b, c = self.b, self.b["c"]
        if kind == "trend":
            hh, ll = lab.shift(lab.highest(b["h"], look), 1), lab.shift(lab.lowest(b["l"], look), 1)
            with np.errstate(invalid="ignore"):
                up = (c > hh) & (lab.shift(c, 1) <= lab.shift(hh, 1)) & (self.tr4 > 0.9)
                dn = (c < ll) & (lab.shift(c, 1) >= lab.shift(ll, 1)) & (self.tr4 < -0.9)
            i = np.flatnonzero((up | dn) & (np.arange(len(c)) >= self.lo) & np.isfinite(self.atr["chart"]))
            return pd.DataFrame(dict(i=i, dir=np.where(up[i], 1, -1)))
        if kind == "random":
            r = lab.random_signals(b, n or {"1h": 4000, "15m": 9000, "5m": 15000}[self.tf], self.lo, seed=seed + lab.MAJORS.index(self.sym))
            return r[["i", "dir"]]
        ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{self.tf}.parquet"), filters=[("sym", "==", self.sym)],
                             columns=["i", "t", "dir", "trig", "px", "ref", "sl", "exp", "tp2R", "riskATR", "score", "vol_ok"])
        ev = ev[(ev["i"] >= self.lo) & ev.riskATR.between(0.4, 3.0) & (lab.COST * ev.ref / (ev.ref - ev.sl).abs() <= 0.35)]
        ev = ev[ev.dir.to_numpy() * self.tr4[ev["i"].to_numpy()] > 0.9]
        return ev.rename(columns={"sl": "own_sl", "tp2R": "own_tp2"}).drop(columns=["t", "riskATR"]).reset_index(drop=True)

    def exit_flags(self, p):
        c, n = self.b["c"], len(self.b["c"])
        xl, xs = np.zeros(n, bool), np.zeros(n, bool)
        if p.ema:
            e = self._ema.setdefault(p.ema, lab.ema(c, p.ema))
            xl |= c < e; xs |= c > e
        if p.don:
            if p.don not in self._don:
                self._don[p.don] = (lab.shift(lab.lowest(self.b["l"], p.don), 1), lab.shift(lab.highest(self.b["h"], p.don), 1))
            lo, hi = self._don[p.don]
            with np.errstate(invalid="ignore"):
                xl |= c < lo; xs |= c > hi
        return xl, xs

    def trades(self, ev, p, cost=lab.COST):
        """Every signal of ev traded on its own under plan p."""
        b, m, i = self.b, len(ev), ev["i"].to_numpy(np.int64)
        d, a = ev["dir"].to_numpy(np.int64), self.atr[p.unit]
        px = ev["px"].to_numpy(float) if "px" in ev else np.full(m, np.nan)
        ref = np.where(np.isnan(px), b["c"][i], px)
        sl = ev["own_sl"].to_numpy(float) if p.stop == 0 else ref - d * p.stop * a[i]
        tp2 = ev["own_tp2"].to_numpy(float) if p.tp2 == -1 else np.full(m, p.tp2, float)
        xp = ev["exp"].to_numpy(np.int64) if "exp" in ev else np.full(m, 24, np.int64)
        xl, xs = self.exit_flags(p)
        r = _run(b["o"], b["h"], b["l"], b["c"], a, xl, xs, i, d, px, sl, xp, tp2, p.tp1, p.f1, p.f2,
                 int(round(p.days * 86_400_000 / b["step"])), p.be, p.start, p.trail, p.frozen, cost)
        out = pd.DataFrame(dict(sym=self.sym, tf=self.tf, i=i, dir=d, t=b["t"][i], fill_i=r[:, 0].astype(int), exit_i=r[:, 1].astype(int),
                                gross=r[:, 4], net=r[:, 5], mfe=r[:, 7], mae=r[:, 8], stage=r[:, 9], riskpct=r[:, 10]))
        out["why"] = np.array(WHY, dtype=object)[r[:, 6].astype(int)]
        out["filled"] = out.fill_i >= 0
        out["xt"] = b["t"][np.minimum(out.exit_i.to_numpy(), len(b["t"]) - 1)]
        out["hold_h"] = np.where(out.filled, (out.exit_i - out.fill_i + 1) * b["step"] / 3.6e6, np.nan)
        if "trig" in ev:
            out["trig"] = ev["trig"].to_numpy()
        return out


def extras(tr):
    """What lab.summary does not show: both halves, long and short, drawdown and yearly result in R."""
    t = tr[tr.filled & (tr.why != "END")].sort_values("xt", kind="stable")
    if len(t) < 5:
        return {}
    yr, net = pd.to_datetime(t["t"], unit="ms").dt.year.to_numpy(), t.net.to_numpy()
    mean = lambda k: float(net[k].mean()) if k.any() else np.nan
    dd = lambda x: float((np.maximum.accumulate(np.concatenate([[0.0], np.cumsum(x)])) - np.concatenate([[0.0], np.cumsum(x)])).max())

    def streak(x):
        best = run = 0
        for v in x:
            run = run + 1 if v <= 0 else 0
            best = max(best, run)
        return best
    g = [x.net.to_numpy() for _, x in t.groupby("sym")]
    span = t.groupby("sym")["t"].agg(lambda x: max((x.max() - x.min()) / (365.25 * 86_400_000), 0.05))
    wk = np.arange(lab.START // lab.WEEK, int(t.xt.max()) // lab.WEEK + 1)
    W = np.bincount((t.xt.to_numpy() // lab.WEEK - wk[0]).astype(int), net, len(wk))
    return dict(h1=mean(yr <= 2022), h2=mean(yr >= 2023), long=mean(t.dir.to_numpy() == 1), short=mean(t.dir.to_numpy() == -1),
                R_yr=float(net.sum() / span.sum()), dd_coin=float(np.median([dd(x) for x in g])), dd_worst=max(dd(x) for x in g), dd_pool=dd(net),
                streak=float(np.median([streak(x) for x in g])), sharpe=float(W.mean() / W.std() * np.sqrt(52)),
                stop_pct=float(100 * t.riskpct.median()), pct_trade=float(100 * (net * t.riskpct.to_numpy()).mean()),
                open_end=int((tr.why == "END").sum()))


def one_coin(job):
    """All plans for one coin; returns one trade list per plan, already one position at a time."""
    sym, tf, kind, plans, kw = job
    C = Coin(sym, tf)
    ev = C.entries(kind, **kw)
    return [lab.one_at_a_time(C.trades(ev, p)) for p in plans]


def run(tf, kind, plans, workers=2, coins=lab.MAJORS, **kw):
    """plans: {name: Plan}. Returns {name: trades of all coins}."""
    jobs = [(s, tf, kind, list(plans.values()), kw) for s in coins]
    parts = lab.pmap(one_coin, jobs, workers) if workers > 1 else [one_coin(j) for j in jobs]
    return {n: pd.concat([p[k] for p in parts], ignore_index=True) for k, n in enumerate(plans)}


def report(tf, kind, plans, res, quiet=True):
    """Register every plan through lab.trial and print one compact table."""
    rows = []
    for n, p in plans.items():
        s = lab.trial(FAMILY, f"{tf} {kind} | {n}", res[n], params=dict(tf=tf, entry=kind, **asdict(p)), quiet=quiet)
        rows.append(dict(tf=tf, entry=kind, plan=n, **{k: s.get(k) for k in ("n", "per_year", "win", "gross", "net", "lo", "hi", "t", "pf", "hold_h", "coins_pos", "by_year")}, **extras(res[n])))
    d = pd.DataFrame(rows)
    show = d[["plan", "n", "per_year", "win", "gross", "net", "t", "pf", "R_yr", "sharpe", "dd_coin", "dd_pool", "streak", "h1", "h2", "long", "short", "coins_pos", "hold_h", "stop_pct"]]
    print(f"\n=== {tf} {kind}")
    print(show.to_string(index=False, formatters={k: (lambda x: f"{x:+.3f}") for k in ("gross", "net", "h1", "h2", "long", "short")} |
                         {k: (lambda x: f"{x:.1f}") for k in ("win", "t", "R_yr", "dd_coin", "dd_pool", "hold_h", "per_year", "streak")} |
                         {k: (lambda x: f"{x:.2f}") for k in ("pf", "sharpe", "stop_pct")}), flush=True)
    return d


def selfcheck():
    """The simulator must give lab.simulate's numbers wherever lab.simulate can express the plan."""
    worst = 0.0
    for tf in ("1h", "15m"):
        C = Coin("ETHUSDT", tf)
        full = lab.bars("ETHUSDT", tf)
        for kind in ("trend", "random", "v1"):
            ev = C.entries(kind)
            for p, x in ((Plan(trail=5), lab.Exits(tp1R=0, tp2R=0, max_bars=0, trailR=0, trail_atr=5)),
                         (Plan(tp1=2, tp2=3, days=2), lab.Exits(max_bars=int(2 * 86_400_000 / full["step"]))),
                         (Plan(tp1=1.5, trail=4, start=1, be=1), lab.Exits(tp1R=1.5, tp2R=0, max_bars=0, beR=1, trailR=1, trail_atr=4)),
                         (Plan(tp1=0, tp2=5, be=2), lab.Exits(tp1R=0, tp2R=5, max_bars=0, beR=2))):
                mine = C.trades(ev, p)
                e2 = ev.copy(); px = ev["px"].to_numpy() if "px" in ev else np.full(len(ev), np.nan)
                ref = np.where(np.isnan(px), full["c"][ev["i"]], px)
                e2["sl"] = ref - ev["dir"] * p.stop * C.atr["chart"][ev["i"]]
                ref_ = lab.simulate(full, e2, x)
                assert (mine.filled.to_numpy() == ref_.filled.to_numpy()).all() and (mine.exit_i.to_numpy() == ref_.exit_i.to_numpy()).all()
                df = np.nanmax(np.abs(mine.net.to_numpy() - ref_.net.to_numpy())); worst = max(worst, df)
                print(f"{tf:4s} {kind:7s} {str(x)[6:70]:64s} n={len(ev):5d} max difference {df:.2e}")
    print("largest difference in R:", worst)


if __name__ == "__main__":
    selfcheck()
