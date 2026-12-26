"""Breadth family, step 1: tables of possible buys, with what the rest of the market was doing at the same candle close.

Every row is a buy at the next open with the exits of the fast-fall rule: stop 1.5 x ATR14 of the 1h chart, out after 4 hours.
    falls   every candle on which the coin, Bitcoin or Ethereum has fallen at least 0.5 of its own daily ATR within 1, 2 or 4 hours,
            or at least half of the coins have fallen 0.75 or more within 4 hours
    random  one candle in twenty, whatever happened
Columns (all known at the close of candle i; higher timeframes with TradingView's timing)
    f1 f2 f4        fall of the coin over 1, 2, 4 hours in its own daily ATR14 (positive = fell)
    T  dp  up       daily trend (+1 / 0 / -1), daily ATR in % of price, last candle closed up
    B_ and E_       the same readings for Bitcoin and Ethereum
    res4            fall over 4 hours beyond (beta x Bitcoin's fall), in daily ATRs; beta from 720 hourly returns
    n50 n75 n100    how many OTHER coins have fallen 0.5 / 0.75 / 1.0 daily ATR within 4 hours; m50 the same within 1 hour at 0.35; nc = other coins with data
    t_in t_out      times of entry and exit

    python breadth_table.py 5m      writes the tables to a temporary folder and checks them against candidates.fast_fall
"""
import gc, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab
from candidates import ind, atr1h, daily_up

OUT = os.environ.get("BREADTH_OUT", os.path.join(tempfile.gettempdir(), "breadth_out")); os.makedirs(OUT, exist_ok=True)
H = 3_600_000
LO, HI = lab.START, int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)
KEEP = ["i", "sl", "fill_i", "exit_i", "entry", "gross", "net", "filled", "why", "riskpct", "hold_h", "t", "sym", "tf", "mfe", "mae"]


def readings(sym, tf):
    """Candles of the coin plus the readings other coins need from it."""
    b = lab.bars(sym, tf); c, st = b["c"], b["step"]
    D = ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"]))
    r = dict(T=ind(b, "1d", daily_up), dp=100 * D / c, up=(c > b["o"]).astype(float))
    for h in (1, 2, 4):
        r[f"f{h}"] = (lab.shift(c, h * H // st) - c) / D
    r["p4"] = 100 * (lab.shift(c, 4 * H // st) - c) / lab.shift(c, 4 * H // st)
    for k in r: r[k][:lab.WARMUP[tf]] = np.nan
    return b, r


def beta(b, btc, hours=720):
    """Slope of the coin's hourly returns on Bitcoin's over the last 720 closed hours."""
    x, y = lab.htf_pine(b, "1h"), lab.resample({k: btc[k] for k in ("t", "o", "h", "l", "c")}, H)
    yc = pd.Series(y["c"], y["t"]).reindex(x["t"]).values
    r, q = pd.Series(np.log(x["c"])).diff(), pd.Series(np.log(yc)).diff()
    return lab.up((r.rolling(hours).cov(q) / q.rolling(hours).var()).values, x["map"])


def at(grid, t, x):
    """x (on Bitcoin's time grid) at the times t; empty where Bitcoin has no candle."""
    j = np.clip(np.searchsorted(grid, t), 0, len(grid) - 1)
    return np.where(grid[j] == t, x[j], np.nan)


def build(tf):
    btc, R = readings("BTCUSDT", tf); grid = btc["t"]; n = len(grid)
    print("first pass", flush=True)
    F4, F1 = np.full((len(lab.MAJORS), n), np.nan, np.float32), np.full((len(lab.MAJORS), n), np.nan, np.float32)
    ref = {}
    for k, s in enumerate(lab.MAJORS):
        b, r = readings(s, tf); j = np.searchsorted(grid, b["t"]); assert (grid[j] == b["t"]).all()
        F4[k, j], F1[k, j] = r["f4"], r["f1"]
        if s in ("BTCUSDT", "ETHUSDT"):
            ref[s[0]] = {q: np.full(n, np.nan) for q in r}
            for q in r: ref[s[0]][q][j] = r[q]
        del b, r; gc.collect()
    N = {"n50": F4 >= .5, "n75": F4 >= .75, "n100": F4 >= 1, "m50": F1 >= .35, "nc": np.isfinite(F4)}
    tot = {q: v.sum(0).astype(float) for q, v in N.items()}
    falls, rand = [], []
    for k, s in enumerate(lab.MAJORS):
        b, r = readings(s, tf); t, c = b["t"], b["c"]; U = atr1h(b); D = r["dp"] * c / 100
        r["beta"] = beta(b, btc) if s != "BTCUSDT" else np.ones(len(c))
        for q in tot: r[q] = at(grid, t, tot[q] - N[q][k])
        for z in "BE":
            for q in ("f1", "f2", "f4", "T", "dp", "up"): r[f"{z}_{q}"] = at(grid, t, ref[z][q])
        r["res4"] = (r["p4"] - r["beta"] * at(grid, t, ref["B"]["p4"])) / r["dp"]
        ok = (np.arange(len(c)) >= lab.WARMUP[tf]) & (t >= LO) & (t < HI) & np.isfinite(U) & np.isfinite(D)
        with np.errstate(invalid="ignore"):
            big = np.zeros(len(c), bool)
            for q in ("f1", "f2", "f4", "B_f1", "B_f2", "B_f4", "E_f4"): big |= r[q] >= .5
            big |= (r["n75"] + (r["f4"] >= .75)) >= .5 * (r["nc"] + 1)
        rng = np.random.default_rng(11 + k)
        for m, box in ((ok & big, falls), (ok & (rng.random(len(c)) < .05), rand)):
            i = np.flatnonzero(m)
            tr = lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i])), lab.Exits(0, 0, 0, max_bars=4 * H // b["step"]), U)[KEEP]
            for q in r: tr[q] = r[q][i].astype(np.float32 if q not in ("f1", "f2", "f4") else float)
            tr["t_in"] = t[np.minimum(i + 1, len(t) - 1)]; tr["t_out"] = t[np.minimum(tr.exit_i, len(t) - 1)] + b["step"]
            box.append(tr)
        print(s, len(falls[-1]), len(rand[-1]), flush=True)
        del b, r; gc.collect()
    for nm, box in (("falls", falls), ("random", rand)):
        d = pd.concat(box, ignore_index=True)
        for q in ("sym", "tf", "why"): d[q] = d[q].astype("category")
        d.to_parquet(f"{OUT}/{nm}_{tf}.parquet"); print(nm, len(d), f"{d.memory_usage(deep=True).sum() / 1e6:.0f} MB")


if __name__ == "__main__":
    tf = sys.argv[1] if len(sys.argv) > 1 else "5m"
    build(tf)
    d = pd.read_parquet(f"{OUT}/falls_{tf}.parquet"); d["sym"], d["tf"] = d["sym"].astype(str), d["tf"].astype(str)
    s = lab.summary(lab.one_at_a_time(d[(d["T"] == 1) & (d.f4 >= 1)]), boot=0)
    print("parity gate: own trend up, 4h fall >= 1.0 daily ATR:", s["n"], s["win"], s["net"], "(candidates.fast_fall on 5m: 1239, 61.1784, 0.3126; on 15m: 969, 61.4035, 0.2587)")
