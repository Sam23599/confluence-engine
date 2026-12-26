"""The compact trend score: eight readings of the trend at different speeds, each between -1 and +1, plain average x 100.
Everything is read from CLOSED 1-hour, 4-hour and daily candles of the coin and of BTCUSDT, so it is the same number on a
5m, 15m and 1h chart and changes once an hour.

    python score_final.py 1h      thresholds, exits, leave one reading out, halves, sides

 1 move4h   (close - close 4 hours ago) / (2 x ATR14 of 1h), divided by 2
 2 macd4h   MACD(12,26,9) histogram of 4h / ATR14 of 4h, divided by 0.5
 3 macd1d   the same on daily candles, divided by 0.5
 4 rsi4h    (RSI14 of 4h - 50) / 25
 5 btc1d    BTC (close - close 24 hours ago) / (sqrt(24) x ATR14 of 1h), divided by 2
 6 btctr    BTC 1h trend: average of sign(close-EMA50), sign(EMA20-EMA50), sign(close-EMA200)
 7 pos1d    where the 1h close sits in the last 24 hours' range:  2 x (close - low) / (high - low) - 1
 8 pos30d   the same for the last 720 hours
"""
import sys
from score_core import *
READ = ["move4h", "macd4h", "macd1d", "rsi4h", "btc1d", "btctr", "pos1d", "pos30d"]
_btc = {}


def hourly(sym):
    """All eight readings (and a few spare ones) for every closed 1-hour candle."""
    b = lab.bars(sym, "1h"); h, l, c = b["h"], b["l"], b["c"]; a = lab.atr(h, l, c); D = {}
    with np.errstate(all="ignore"):
        D["move4h"] = (c - lab.shift(c, 4)) / (2 * a) / 2
        for nm, tf in (("4h", "4h"), ("1d", "1d")):
            x = lab.htf(b, tf); D["macd" + nm] = lab.up(lab.macd_hist(x["c"]) / lab.atr(x["h"], x["l"], x["c"]), x["map"]) / 0.5
            D["rsi" + nm] = (lab.up(lab.rsi(x["c"]), x["map"]) - 50) / 25
            e20, e50, e200 = (lab.ema(x["c"], k) for k in (20, 50, 200))
            D["tr" + nm] = lab.up((np.sign(x["c"] - e50) + np.sign(e20 - e50) + np.sign(x["c"] - e200)) / 3, x["map"])
        e20, e50, e200 = (lab.ema(c, k) for k in (20, 50, 200))
        D["tr1h"] = (np.sign(c - e50) + np.sign(e20 - e50) + np.sign(c - e200)) / 3
        D["mom1d"] = (c - lab.shift(c, 24)) / (np.sqrt(24) * a) / 2
        D["rsi1h"] = (lab.rsi(c) - 50) / 25
        D["dist1h"], D["macd1h"], D["mom7d"] = (c - e50) / a / 5, lab.macd_hist(c) / a / 0.5, (c - lab.shift(c, 168)) / (np.sqrt(168) * a) / 2
        for nm, k in (("pos1d", 24), ("pos7d", 168), ("pos30d", 720)):
            hh, ll = lab.highest(h, k), lab.lowest(l, k); D[nm] = 2 * (c - ll) / (hh - ll) - 1
    if sym == "BTCUSDT":
        q = D
    else:
        if "x" not in _btc: _btc["x"] = hourly("BTCUSDT")
        t0, B = _btc["x"]["t"], _btc["x"]; j = np.clip(np.searchsorted(t0, b["t"]), 0, len(t0) - 1); ok = t0[j] == b["t"]
        q = {k: np.where(ok, B[k][j], np.nan) for k in ("mom1d", "mom7d", "tr1h", "tr4h", "tr1d")}
    D["btc7d"] = q["mom7d"]; D["btc1d"], D["btctr"], D["btctr4"], D["btctrd"] = q["mom1d"], q["tr1h"], q["tr4h"], q["tr1d"]
    D = {k: np.clip(np.nan_to_num(v), -1, 1) for k, v in D.items()}
    D["t"], D["atr"] = b["t"], a
    return D


def score(D, names=READ): return 100 * np.mean([D[k] for k in names], axis=0)


def trades(sym, tf, thr, x=WIDE, stop=STOP, names=READ, D=None, side=0, s1=None):
    """Read once an hour, when a 1h candle closes: long at score >= thr, short at <= -thr, market order at the next open."""
    b = lab.bars(sym, tf); D = D or hourly(sym); s1 = score(D, names) if s1 is None else s1
    if tf == "1h": s, a = s1, D["atr"]
    else:
        m = lab.htf(b, "1h")["map"]; s, a = lab.up(s1, m), lab.up(D["atr"], m)
    n = len(b["c"]); d = np.where(s >= thr, 1, np.where(s <= -thr, -1, 0))
    ok = (d != 0) & (b["t"] >= lab.START) & (np.arange(n) >= lab.WARMUP[tf]) & ((b["t"] + b["step"]) % 3_600_000 == 0) & np.isfinite(a)
    if side: ok &= d == side
    i = np.flatnonzero(ok); i = i[i < n - 1]
    w = wide_trades(b, i, d[i], a, x, stop); w["s"] = np.abs(s[i])
    return lab.one_at_a_time(w)


def split(tr):
    """Halves, sides and years of a variant already logged."""
    yr = year(tr["t"]); S = lambda q: lab.summary(q, boot=0)
    a, b, L, H = S(tr[yr <= 2022]), S(tr[yr >= 2023]), S(tr[tr.dir == 1]), S(tr[tr.dir == -1])
    print(f"      2020-22 {a['net']:+.3f} (t {a['t']:+.1f})  2023-24 {b['net']:+.3f} (t {b['t']:+.1f}) | long {L['net']:+.3f} (t {L['t']:+.1f}, n {L['n']})  "
          f"short {H['net']:+.3f} (t {H['t']:+.1f}, n {H['n']}) | {lab.summary(tr, boot=0)['by_year']}")


if __name__ == "__main__":
    tf = sys.argv[1]; DD = {s: hourly(s) for s in lab.MAJORS}
    if tf == "1h":                                                                 # same numbers as the shared readings?
        f = feats.load("ETHUSDT", "1h", columns=["t", "rsi_4h", "macdh_1d", "btc_tr_1h", "rngpos_30d", "mom_4h"]); D = DD["ETHUSDT"]; z = slice(6000, None)
        for a_, b_ in (("rsi4h", (f.rsi_4h - 50) / 25), ("macd1d", f.macdh_1d / .5), ("btctr", f.btc_tr_1h), ("pos30d", 2 * f.rngpos_30d - 1), ("move4h", f.mom_4h / 2)):
            print("check", a_, "largest difference", float(np.abs(D[a_][z] - np.clip(b_.to_numpy(float), -1, 1)[z]).max()))
    run = lambda name, thr=30, **k: (lambda tr: (lab.trial(FAM, f"{tf} trend score {name}", tr, dict(tf=tf, thr=thr, **{q: str(v) for q, v in k.items()})), split(tr)))(
        pd.concat([trades(s, tf, thr, D=DD[s], **k) for s in lab.MAJORS]))
    q = np.concatenate([np.abs(score(DD[s]))[(DD[s]["t"] >= lab.START)] for s in lab.MAJORS])
    print("share of hours with |score| above 10..70:", [round(float((q >= k).mean()), 2) for k in range(10, 80, 10)])
    for thr in (10, 20, 30, 40, 50, 60): run(f"thr {thr}", thr)
