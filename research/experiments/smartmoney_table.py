"""One wide table per chart: every v1 setup (A, B, C, D), what was known at its signal candle, and how it would have
ended under a few wide-stop, slow-exit rules. The other smartmoney scripts only filter this table.

    python smartmoney_table.py 1h 15m 5m        discovery coins, trades 2020-2024

Added to the v1 table
- ext_bars   candles since the sweep extreme        depth     how far the sweep went beyond the level, in ATRs
- sw_vol     volume of the extreme candle against its 20-candle average
- leg        close minus sweep extreme, in ATRs     gap / ob  size of the fair value gap in ATRs, order block yes/no
- room       distance to the nearest opposing big level (previous day, Asia, London) in ATRs, 99 = none in the way
Stop and trail rules (EXITS): c = chart ATR, h = ATR of the last closed 1h candle, q = ATR of the last closed 4h candle.
"""
import os, sys, tempfile
import numpy as np
import pandas as pd
import numba as nb

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, feats

TMP = os.environ.get("SM_TMP") or os.path.join(tempfile.gettempdir(), "smartmoney")
NONE = dict(tp1R=0, tp2R=0, f1=0.0, max_bars=0)
# name: (ATR used, stop at least this many ATRs (0 = v1's own stop), exit rule)
EXITS = {
    "v1stop_t5c": ("c", 0.0, lab.Exits(**NONE, trailR=0, trail_atr=5)),
    "c3_t5c": ("c", 3.0, lab.Exits(**NONE, trailR=0, trail_atr=5)),
    "h3_t5h": ("h", 3.0, lab.Exits(**NONE, trailR=0, trail_atr=5)),
    "q3_t5q": ("q", 3.0, lab.Exits(**NONE, trailR=0, trail_atr=5)),
    "h3_fix": ("h", 3.0, lab.Exits(tp1R=2, f1=.5, tp2R=3, max_bars=-7)),       # half at 2R, rest at 3R, one week at most
}
FEATS = ["t", "atr", "atr_pct", "atr_rank", "bbw_rank", "vol_ratio", "tr_1h", "tr_4h", "tr_1d", "adx_4h", "mom_1d", "mom_7d",
         "mom_30d", "rngpos_7d", "rngpos_30d", "btc_tr_4h", "btc_tr_1d", "hour_utc", "dow", "atr_1h", "atr_4h", "eff",
         "pdh", "pdl", "orh", "orl", "asiah", "asial", "lonh", "lonl", "ph1h", "pl1h", "ph15", "pl15"]
KEEP = ["atr_pct", "atr_rank", "bbw_rank", "tr_1h", "tr_4h", "tr_1d", "adx_4h", "mom_1d", "mom_7d", "mom_30d", "rngpos_7d",
        "rngpos_30d", "btc_tr_4h", "btc_tr_1d", "hour_utc", "dow", "atr_1h", "atr_4h", "eff"]
LOWS = dict(pd="pdl", h1="pl1h", m15="pl15", asia="asial", lon="lonl", **{"or": "orl"})
HIGHS = dict(pd="pdh", h1="ph1h", m15="ph15", asia="asiah", lon="lonh", **{"or": "orh"})


@nb.njit(cache=True)
def _facts(h, l, a, I, D, SL, PX):
    m = len(I)
    ext, gap = np.full(m, -1), np.full(m, np.nan)
    for q in range(m):
        i, d = I[q], D[q]
        x = SL[q] + d * 0.15 * a[q]
        for k in range(i, max(i - 60, 1), -1):
            if abs((l[k] if d == 1 else h[k]) - x) <= 1e-9 * x:
                ext[q] = k
                break
        if not np.isnan(PX[q]):
            for k in range(i, max(i - 60, 2), -1):
                near, far = (l[k], h[k - 2]) if d == 1 else (h[k], l[k - 2])
                if (near - far) * d > 0 and abs(0.5 * (near + far) - PX[q]) <= 1e-9 * PX[q]:
                    gap[q] = (near - far) * d / a[q]
                    break
    return ext, gap


def stop(ev, f, unit, mult):
    """v1's stop, moved out so the distance is at least `mult` ATRs of the chosen timeframe."""
    risk = (ev.ref - ev.sl) * ev.dir
    if mult:
        a = ev.atr if unit == "c" else ev["atr_1h"] if unit == "h" else ev["atr_4h"]
        risk = np.maximum(risk, mult * a)
    return ev.ref - ev.dir * risk


def run(b, f, ev, name):
    unit, mult, x = EXITS[name]
    if x.max_bars == -7:
        x = lab.replace(x, max_bars=7 * 86_400_000 // b["step"])
    e = ev.assign(sl=stop(ev, f, unit, mult)).drop(columns=["tp2R"], errors="ignore")
    ser = None if unit == "c" else f["atr_1h" if unit == "h" else "atr_4h"].to_numpy(float)
    return lab.simulate(b, e, x, ser)


def build(job):
    sym, tf = job
    b, f = lab.bars(sym, tf), feats.load(sym, tf, columns=FEATS)
    assert (b["t"] == f["t"].values).all()
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{tf}.parquet"), filters=[("sym", "==", sym)])
    ev = ev[ev.t >= lab.START].reset_index(drop=True)
    i, d = ev.i.to_numpy(), ev.dir.to_numpy()
    for k in KEEP:
        ev[k] = f[k].to_numpy()[i]
    ext, gap = _facts(b["h"], b["l"], ev.atr.to_numpy(), i, d, ev.sl.to_numpy(), ev.px.to_numpy())
    ok = (ext > 2) & ev.trig.isin(["A", "D"]).to_numpy()
    ev["ext_bars"] = np.where(ok, i - ext, np.nan)
    x = ev.sl + d * 0.15 * ev.atr
    lev = np.full(len(ev), np.nan)
    for nm in LOWS:
        for side, cols in ((1, LOWS), (-1, HIGHS)):
            k = ok & (ev.sweep == nm).to_numpy() & (d == side)
            lev[k] = f[cols[nm]].to_numpy()[ext[k] - 2]
    ev["depth"] = np.where(ok, (lev - x) * d / ev.atr, np.nan)
    ev["sw_vol"] = np.where(ok, f["vol_ratio"].to_numpy()[np.maximum(ext, 0)], np.nan)
    ev["leg"] = np.where(ok, (b["c"][i] - x) * d / ev.atr, np.nan)
    ev["gap"] = np.where(ev.trig == "A", gap, np.where(ev.trig == "D", ev.c_zone / 0.6 * 0.8, np.nan))
    ev["ob"] = (ev.trig == "A") & (ev.c_zone - 0.6 * np.clip(ev.gap / 0.8, 0, 1) > 0.2)
    room = np.full(len(ev), 99.0)
    for up_, dn_ in (("pdh", "pdl"), ("asiah", "asial"), ("lonh", "lonl")):
        z = (np.where(d == 1, f[up_].to_numpy()[i], f[dn_].to_numpy()[i]) - ev.ref) * d / ev.atr
        room = np.where(z > 0, np.minimum(room, z), room)
    ev["room"] = room
    out = [ev.assign(entry_as="v1"), ev[ev.trig == "A"].assign(entry_as="market", px=np.nan, ref=b["c"][i[ev.trig == "A"]])]
    ev = pd.concat(out, ignore_index=True)
    for name in EXITS:
        r = run(b, f, ev, name)
        for k in ("fill_i", "exit_i", "gross", "net", "why", "hold_h", "riskpct"):
            ev[f"{name}.{k}"] = r[k].to_numpy()
    fl = ev.select_dtypes("float64").columns
    return ev.astype({k: "float32" for k in fl if k not in ("px", "ref", "sl", "atr")})


def path(tf): return os.path.join(TMP, f"events_{tf}.parquet")


def load(tf, columns=None): return pd.read_parquet(path(tf), columns=columns)


def view(ev, name):
    """Outcome columns of one exit rule in the layout lab.one_at_a_time and lab.trial expect."""
    t = ev.drop(columns=[c for c in ev.columns if "." in c])
    for k in ("fill_i", "exit_i", "gross", "net", "why", "hold_h", "riskpct"):
        t[k] = ev[f"{name}.{k}"].to_numpy()
    t["filled"] = t.fill_i >= 0
    return t


if __name__ == "__main__":
    os.makedirs(TMP, exist_ok=True)
    for tf in sys.argv[1:] or ["1h", "15m", "5m"]:
        d = pd.concat(lab.pmap(build, [(s, tf) for s in lab.MAJORS], 2), ignore_index=True)
        d.to_parquet(path(tf))
        print(tf, len(d), "rows", d[["ext_bars", "depth", "sw_vol", "leg", "gap", "room"]].describe().round(2).to_string(), flush=True)
