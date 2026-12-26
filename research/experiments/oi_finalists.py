"""The finalists of the open interest study, written down before the checks were opened.
    python -m experiments.oi_finalists                     stress tests on discovery
    python -m experiments.oi_finalists check               one look at both checks (majors 2025; seven other coins 2021-12 to 2025-12)

crowd 2%   rank R of Binance's long/short account ratio among its last 8640 five-minute values (30 days, the present one included). At a 5-minute close: R <= 0.02 buy,
           R >= 0.98 short, at the next open. Stop 3 x ATR(14) of the last closed 1h candle, out after 24 hours (288 candles). One trade at a time per coin.
crowd 5%   the same with 0.05 / 0.95 and a stop of 1.5 ATR.
flush own  full daily downtrend, price fell 0.75 daily ATRs or more in 4 hours and the coin's open interest (in coins) fell 2% or more in the last hour: buy at the next open,
           stop 1.5 x 1h ATR, out after 4 hours.
flush all  the same with the middle value of the ten majors' open interest changes, 1% or more down in the last hour.
Only the two crowd rules passed the mark on discovery (against random entries). The two flushes did not (t against the plain fall 1.3); they are looked at because trades in
falling markets matter most, and are reported as not proven whatever the checks say.

Yardsticks: random entries of the same side and exits (crowd: weighted like the rule's own mix of sides); price alone = close in the top / bottom of its last 30 days, or the plain
fall, with the level set by counts only so that it makes as many trades."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O
from experiments.oi_crowd import cut, fit, BACK, _hours
from experiments.oi_crowd2 import signals

RULES = {"crowd 2%": dict(lim=.02, stop=3.0, hold=24), "crowd 5%": dict(lim=.05, stop=1.5, hold=24), "flush own": dict(own=-2, stop=1.5, hold=4), "flush all": dict(market=-1, stop=1.5, hold=4)}


def market(part):
    """Middle value of the majors' open interest change over the last hour at each 5-minute close, by time."""
    where = PARTS[part][0]; out = []
    for s in lab.MAJORS: t0, z = O.rows(s); bad = pd.Series(O.broken(z["oi"]).astype(float)); v = pd.Series(z["oi"]).ffill(limit=2); d = 100 * (v / v.shift(12) - 1); d[bad.rolling(24, min_periods=1).max() > 0] = np.nan; out.append(pd.Series(d.to_numpy(), index=t0 + np.arange(len(d)) * O.GRID))
    return pd.concat(out, axis=1).median(axis=1)                          # index = snapshot time = time of the candle's close


def when(k, r, mk=None):
    """Signal candles and sides of a rule on one coin."""
    if "lim" in r:
        a = k["acc"]; i = np.flatnonzero(k["live"] & np.isfinite(a) & ((a <= r["lim"]) | (a >= 1 - r["lim"]))); return i, np.where(a[i] <= r["lim"], 1, -1)
    m = k["live"] & (k["T"] == -1) & (k["fall"] >= .75)
    if "own" in r: m = m & (k["d1h"] <= r["own"])
    else: m = m & (mk.reindex(k["b"]["t"] + k["b"]["step"]).to_numpy() <= r["market"])
    i = np.flatnonzero(m); return i, np.ones(len(i), int)


def _run(j):
    sym, part, name, mk, tf, older = j; r = RULES[name]; k = O.coin(sym, part, tf, older); i, s = when(k, r, mk); return O.single(O.take(k, i, s, stop=r["stop"], hold_h=r["hold"], keep=["T", "fall", "acc", "d1h"]))


def run(name, part="discovery", tf="5m", older=0, mk=None):
    return pd.concat(lab.pmap(_run, [(s, part, name, mk, tf, older) for s in PARTS[part][1]], 5), ignore_index=True)


# --------------------------------------------------------------------------- the same trades under worse conditions
def _stress(j):
    sym, part, t, r = j; k = O.coin(sym, part); b = k["b"]; i, d = t.i.to_numpy(), t.dir.to_numpy(); R0 = t.risk.to_numpy(); n = r["hold"] * 12; t = t.copy()
    sl = b["c"][i] - d * R0; q = lab.simulate(b, pd.DataFrame(dict(i=np.minimum(i + 1, len(b["c"]) - 2), dir=d, sl=sl)), lab.Exits(0, 0, 0, max_bars=n), k["U"])                 # one candle late, stop and risk unit as planned
    t["late"] = np.where(q.filled, (q.gross * q.risk - lab.COST * q.entry) / R0, 0.0); t["missed"] = ~q.filled.to_numpy()
    x = t.exit_i.to_numpy(); out = t.entry.to_numpy() + d * t.gross.to_numpy() * R0; far = np.where(d == 1, out - b["l"][x], b["h"][x] - out); hit = (t.why == "SL").to_numpy(); t["slip"] = t.net - np.where(hit, .25 * np.maximum(far, 0) / R0, 0)
    lx = q.exit_i.to_numpy(); lo = q.entry.to_numpy() + d * (q.gross * q.risk).to_numpy(); lf = np.where(d == 1, lo - b["l"][lx], b["h"][lx] - lo); t["both"] = t.late - np.where((q.why == "SL").to_numpy() & q.filled.to_numpy(), .25 * np.maximum(lf, 0) / R0, 0)
    if sym in lab.MAJORS:
        z = np.load(os.path.join(lab.ROOT, "funding", f"{sym}.npz")); c = np.r_[0, np.cumsum(z["r"])]; at = lambda y: c[np.searchsorted(z["t"], y)]
        t["fund"] = -(at(b["t"][x] + b["step"]) - at(b["t"][t.fill_i.to_numpy()])) * d / t.riskpct.to_numpy()
        f = lab.bars(sym, "5m", "futures"); m = np.searchsorted(f["t"], b["t"][i]); ok = (m < len(f["t"]) - 1); m = np.minimum(m, len(f["t"]) - 2); ok &= f["t"][m] == b["t"][i]
        w = lab.simulate(f, pd.DataFrame(dict(i=m, dir=d, sl=f["c"][m] - d * R0)), lab.Exits(0, 0, 0, max_bars=n)); t["perp"] = np.where(ok & w.filled, w.net, np.nan)
    return t


def stress(t, r, part):
    t = pd.concat(lab.pmap(_stress, [(s, part, g, r) for s, g in t.groupby("sym")], 5), ignore_index=True); m = lambda c: f"{t[c].mean():+.3f}"; w4 = O.versus(t.assign(t=t.t // 4), t.assign(t=t.t // 4, net=0.)); f5, rest = O.five_weeks(t)
    o = f"    as is {t.net.mean():+.3f} | one candle late {m('late')} ({t.missed.mean():.1%} missed) | stops filled 1/4 down to the low {m('slip')} | both {m('both')}"
    if "fund" in t: o += f" | on futures prices {t.perp.mean():+.3f}, funding {t.fund.mean():+.3f}"
    print(o + f"\n    best 5 weeks {f5:.0%} of the profit, without them {rest:+.3f} | t with 4-week blocks {w4['t']:+.1f} | worst trade {t.net.min():+.1f} R, with bad fills {t.slip.min():+.1f} R | coins + {int((t.groupby('sym').net.mean() > 0).sum())}/{t.sym.nunique()}"); return t


def yards(name, t, part, mk):
    """Random entries and price alone for the trades t."""
    r = RULES[name]
    if "lim" in r:
        n = {s: O.random_entries(part, s, hold_h=r["hold"], stop=r["stop"], draws=6) for s in (1, -1)}; w = (t.dir == 1).mean(); a, b = n[1], n[-1]; k = int(len(b) * w / (1 - w)); a, b = (a.sample(k, random_state=1), b) if k <= len(a) else (a, b.sample(int(len(a) * (1 - w) / w), random_state=1))
        return pd.concat([a, b], ignore_index=True), cut(signals("price", .7, r["hold"], r["stop"], part=part), len(t))
    f = O.falls(part, 1, .5); f = f[(f["T"] == -1) & np.isfinite(f.d1h)].reset_index(drop=True); return O.random_entries(part, 1, (-1,), draws=20), O.plain(f, len(t))


if __name__ == "__main__":
    parts = ("valid-time", "valid-coins") if "check" in sys.argv else ("discovery",)
    for part in parts:
        mk = market(part); y = O.coin_years(part); print(f"\n===== {part}: {y:.1f} coin-years with readings")
        for name, r in RULES.items():
            t = run(name, part, mk=mk); rnd, (price, L) = yards(name, t, part, mk); s = O.show("oi finalists", name, t, price, dict(r, yard_level=round(float(L), 3)), part=part, years=y, note=f"{'price alone' if 'lim' in r else 'plain fall'} {L:.3f}")
            v = O.versus(t, rnd); print(f"    random entries {rnd.net.mean():+.3f}, better by {v['diff']:+.3f} (t {v['t']:+.1f})")
            lab.trial("oi yardstick", f"{'' if part == 'discovery' else part + ' '}for {name}", price, dict(level=float(L)), where=part, quiet=True)
            q = pd.to_datetime(t.t, unit="ms").dt.year; print("    " + " ".join(f"{k}: {g.mean():+.2f} ({len(g)})" for k, g in t.net.groupby(q)) + " | buys/shorts " + "/".join(f"{t.net[t.dir == d].mean():+.2f} ({(t.dir == d).sum()})" for d in (1, -1)) + " | daily up/mixed/down " + "/".join(f"{t.net[t['T'] == d].mean():+.2f} ({(t['T'] == d).sum()})" for d in (1, 0, -1)))
            stress(t, r, part)
            if part == "discovery":
                for nm, kw in (("ratio one row older", dict(older=1)), ("read at 15m closes", dict(tf="15m"))): g = run(name, part, mk=mk, **kw); print(f"    {nm}: n={len(g)} {g.net.mean():+.3f}")
        h = pd.concat(lab.pmap(_hours, [(s, part) for s in PARTS[part][1]], 5), ignore_index=True); price = ["m" + n for n in BACK] + ["place"]; o = []
        for q in ("f4", "f24"): a, b = fit(h, q, ["acc"])["acc"], fit(h, q, ["acc"] + price)["acc"]; o.append(f"next {q[1:]}h alone {a[0]:+.3f} (t {a[1]:+.1f}), with past price moves {b[0]:+.3f} (t {b[1]:+.1f})")
        print("crowd ratio, rank 0 to 1, effect on the next move in daily ATRs (minus = the crowd is wrong): " + " | ".join(o), flush=True)
