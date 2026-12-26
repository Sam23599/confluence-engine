"""Shared runner. A variant is a dict: name, tf (5m / 15m), side (1 buy, -1 sell), hold (hours), stop (in U), sig = function(Coin) -> mask.

Yardstick for every trade: the average result of entering at ALL candles of the same coin, calendar month and daily-trend state,
on the same side, with the same stop and time exit. "edge" = trade result minus that. It is a stricter bar than random entries
over the whole period, because it also takes away the luck of having traded in a good month.
"""
from functools import partial
from mlscalp_data import *


class Coin:
    """One coin on one chart: candles, units, readings, predictions. Readings are clock-time based, so the 15m chart uses the 5m
    row that closes at the same moment."""
    def __init__(s, sym, tf):
        s.sym, s.tf, s.b = sym, tf, lab.bars(sym, tf); s.D, s.U, s.T = units(s.b); s.t = s.b["t"]
        z = np.load(os.path.join(TMP, f"mls_{sym}.npz")); t5 = z["t"]; s.names = list(z["names"])
        k = np.clip(np.searchsorted(t5, s.t + s.b["step"] - 300_000), 0, len(t5) - 1); s.k5, s.ok5 = k, t5[k] == s.t + s.b["step"] - 300_000
        X = z["X"][k]; X[~s.ok5] = np.nan; s.X = X
        p = os.path.join(TMP, f"pred_{sym}.npz"); s.p = np.load(p) if os.path.exists(p) else None
        s.ok = valid(s.b) & (s.t >= lab.START) & np.isfinite(s.U) & np.isfinite(s.D); s.cache = {}
        s.month = (pd.to_datetime(s.t, unit="ms").year * 12 + pd.to_datetime(s.t, unit="ms").month).to_numpy()
        s.state = np.nan_to_num(s.T, nan=2).astype(int) + 1                                       # 0 down, 1 mixed, 2 up, 3 unknown
    def __getitem__(s, k): return s.X[:, s.names.index(k)]
    def pred(s, k):
        q = s.p[k][s.k5].astype(float); q[~s.ok5] = np.nan; return q
    def yard(s, hold, side, stop):
        key = (hold, side, stop)
        if key not in s.cache:
            r = every(s.b, s.U, hold, side, stop); g = s.month * 4 + s.state; k = np.isfinite(r) & s.ok; n = g.max() + 1
            w = np.bincount(g[k], minlength=n); m = np.bincount(g[k], r[k], n) / np.maximum(w, 1); s.cache[key] = m[g]
        return s.cache[key]
    def trade(s, mask, side, hold, stop=STOP, late=0):
        i = np.flatnonzero(mask & s.ok); i = i[i + late < len(s.t) - 2]; c = s.b["c"]
        if not len(i): return pd.DataFrame()
        ev = pd.DataFrame(dict(i=i + late, dir=side, sl=c[i + late] - side * stop * s.U[i + late], yard=s.yard(hold, side, stop)[i], state=s.state[i]))
        tr = lab.one_at_a_time(lab.simulate(s.b, ev, exits(s.b, hold), atr_series=s.U)); tr["edge"] = tr.net - tr.yard
        return tr[["sym", "tf", "i", "t", "dir", "gross", "net", "edge", "yard", "state", "filled", "why", "fill_i", "exit_i", "hold_h", "riskpct"]]


def _job(j, variants):
    sym, tf = j; C = Coin(sym, tf); out = {}
    for v in variants:
        if v["tf"] == tf:
            tr = C.trade(v["sig"](C) if callable(v["sig"]) else v["sig"][sym], v["side"], v["hold"], v.get("stop", STOP), v.get("late", 0))
            if len(tr): out[v["name"]] = tr
    return out


def go(variants, workers=2, show=True, coins=lab.MAJORS):
    """Trades of every variant, each one written to the registry."""
    jobs = [(s, tf) for tf in dict.fromkeys(v["tf"] for v in variants) for s in coins]
    parts = lab.pmap(partial(_job, variants=variants), jobs, workers) if workers > 1 else [_job(j, variants) for j in jobs]
    R = {}
    for v in variants:
        q = [p[v["name"]] for p in parts if v["name"] in p]
        if not q: print(v["name"], "no trades"); continue
        R[v["name"]] = tr = pd.concat(q, ignore_index=True)
        lab.trial("mlscalp", v["name"], tr, {k: x for k, x in v.items() if k not in ("name", "sig")}, quiet=True)
        if show: print(text(v["name"], tr), flush=True)
    return R


def text(name, tr):
    s = lab.summary(tr); e = lab.summary(tr, "edge")
    if s["n"] < 5: return f"{name:44s} n={s['n']}"
    t = tr[tr.filled & (tr.why != "END")]; y = pd.to_datetime(t.t, unit="ms").dt.year; w = t.groupby(t.t // lab.WEEK).net.sum().sort_values()
    cut = t[~(t.t // lab.WEEK).isin(w.index[-5:])].net.mean()
    return (f"{name:44s} n={s['n']:5d} {s['per_year']:4.0f}/yr win {s['win']:4.1f} net {s['net']:+.3f} [{s['lo']:+.2f},{s['hi']:+.2f}] t {s['t']:+.1f} PF {s['pf']:.2f} c+{s['coins_pos']:2d} | yard {t.yard.mean():+.3f}"
            f" edge {e['net']:+.3f} [{e['lo']:+.2f},{e['hi']:+.2f}] t {e['t']:+.1f} | 20-22 {t.net[y <= 2022].mean():+.2f} ({t.edge[y <= 2022].mean():+.2f}) 23-24 {t.net[y >= 2023].mean():+.2f} ({t.edge[y >= 2023].mean():+.2f}) | -5wk {cut:+.2f}")
