"""Builds the tables the score work reads: every v1 setup, and a coarse grid of ordinary candles, each with its readings at
the signal candle and its result under both exits.

    python score_data.py 1h        writes ev_<tf>.parquet and grid_<tf>.parquet to a temporary folder
"""
import sys
from score_core import *

GRID_MS = 4 * 3_600_000                                       # ordinary candles: those closing on a 4-hour mark, both directions
HZ = (24, 48, 72)                                             # hours ahead for the volatility-normalised move


def events(job):
    sym, tf = job
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{tf}.parquet"), filters=[("sym", "==", sym)])
    ev = ev[(ev["t"] >= lab.START) & ev.riskATR.between(0.4, 3.0)].reset_index(drop=True)
    b = lab.bars(sym, tf)
    f = feats.load(sym, tf, columns=[c for c in COLS]); a1h = f["atr_1h"].to_numpy(float)
    i = ev["i"].to_numpy(int); g = f.iloc[i].reset_index(drop=True)
    assert (g["t"].to_numpy() == ev["t"].to_numpy()).all() and (b["t"][i] == ev["t"].to_numpy()).all()
    v = lab.simulate(b, ev, V1X)
    w = wide_trades(b, i, ev["dir"].to_numpy(int), a1h)
    out = ev[["sym", "tf", "i", "t", "dir", "trig", "score", "vol_ok", "riskATR"] + ["c_" + k for k in PTR]].copy()
    for p, r in (("v", v), ("w", w)):
        for k in ("gross", "net", "riskpct", "filled", "why", "exit_i", "hold_h"):
            out[f"{p}_{k}"] = r[k].to_numpy()
    X = signed(g, ev["dir"].to_numpy(float)).add_prefix("x_")
    return pd.concat([out, X], axis=1)


def grid(job):
    sym, tf = job
    b = lab.bars(sym, tf); n = len(b["c"])
    f = feats.load(sym, tf, columns=COLS); a1h = f["atr_1h"].to_numpy(float)
    ok = (b["t"] >= lab.START) & (np.arange(n) >= lab.WARMUP[tf]) & ((b["t"] + b["step"]) % GRID_MS == 0) & np.isfinite(a1h)
    i = np.flatnonzero(ok); i = i[i + 1 < n]
    per_h = 3_600_000 // b["step"]
    parts = []
    for d in (1, -1):
        w = wide_trades(b, i, np.full(len(i), d), a1h)
        o = w[["sym", "tf", "i", "t", "dir", "gross", "net", "riskpct", "filled", "why", "exit_i", "hold_h"]].copy()
        for h in HZ:
            j = i + h * per_h; good = j < n; y = np.full(len(i), np.nan)
            y[good] = d * (b["c"][j[good]] - b["o"][i[good] + 1]) / (a1h[i[good]] * np.sqrt(h))
            o[f"y{h}"] = y
        parts.append(pd.concat([o, signed(f.iloc[i].reset_index(drop=True), np.full(len(i), float(d))).add_prefix("x_")], axis=1))
    return pd.concat(parts, ignore_index=True)


if __name__ == "__main__":
    for tf in sys.argv[1:]:
        for nm, fn in (("ev", events), ("grid", grid)):
            d = pd.concat(lab.pmap(fn, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
            d.to_parquet(os.path.join(TMP, f"{nm}_{tf}.parquet"))
            print(tf, nm, d.shape, f"{d.memory_usage().sum() / 1e6:.0f} MB", flush=True)
