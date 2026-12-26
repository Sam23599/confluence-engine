"""The finalists, rebuilt from raw candles only (no cached readings), with every number the write-up needs.

    python experiments/ceiling_final.py [start of a name] [--log]      e.g. "A25" for the recommended slow rule on all charts

Only --log writes to the registry (everything here is in it already). All rules: long shown, short is the exact mirror. Read at a candle close, filled at the next open, one position per coin,
stop 3 ATR(14), trail 5 ATR(14) behind the best high since entry (updated at each close), no target, no time limit.
A  read at each 4h close: (close - close 42 candles ago) / (ATR x sqrt 42) > 0.5 and (close - close 180 candles ago) / (ATR x sqrt 180) > 0.5
   A25 is the same with 0.25 instead of 0.5: more trades
B  read at each 4h close: close above the highest high of the previous 30 candles, close > EMA50, EMA20 > EMA50, close > EMA200
C  read at each 1h close: the last closed 4h candle has close > EMA50, EMA20 > EMA50, close > EMA200, the same for Bitcoin,
   and Bitcoin is lower than 24 hours ago
D  read at each 1h close: close in the top part of its 7-day high-low range, and Bitcoin is lower than 24 hours ago
E  read at each 1h close: five-reading copy of the tree model (weights in `five`; heavy=True is a first version with
   wrongly copied weights, kept because its result was seen and therefore counts as a try)
F  read at each 1h close: close in the top 25% of its 7-day high-low range, nothing else (Bitcoin is used by D only)
A and B use the ATR of 4h candles for stop and trail; C, D, E and F the ATR of 1h candles.
"""
import sys
from ceiling_recent import *


def raw(s, tf, _c={}):
    if (s, tf) not in _c:
        b = lab.bars(s, tf); b["a"] = lab.atr(b["h"], b["l"], b["c"]); _c[s, tf] = b
    return _c[s, tf]


def trend4(s, tf):
    """+1 / -1 when the last closed 4h candle has all three trend conditions on one side, else 0"""
    b = raw(s, tf); x = lab.htf(b, "4h"); c = x["c"]; e20, e50, e200 = (lab.ema(c, k) for k in (20, 50, 200))
    v = ((c > e50) & (e20 > e50) & (c > e200)).astype(int) - ((c < e50) & (e20 < e50) & (c < e200)).astype(int)
    return np.nan_to_num(lab.up(v, x["map"])).astype(int)


def btc(s, x):
    """a Bitcoin series on this coin's candles (0 where Bitcoin has no candle)"""
    B, b = raw("BTCUSDT", "1h"), raw(s, "1h"); j = np.clip(np.searchsorted(B["t"], b["t"]), 0, len(B["t"]) - 1)
    return np.where(B["t"][j] == b["t"], x[j], 0)


def move(b, k): return (b["c"] - lab.shift(b["c"], k)) / (b["a"] * np.sqrt(k))
def btc_day(s): B = raw("BTCUSDT", "1h"); return btc(s, np.nan_to_num(np.sign(B["c"] - lab.shift(B["c"], 24))))


def out(b, tf, side):
    side = np.where((b["t"] >= lab.START) & (np.arange(len(side)) >= lab.WARMUP[tf]) & np.isfinite(b["a"]), side, 0)
    i = np.flatnonzero(side); return b["t"][i] + b["step"], side[i].astype(int)


def A(s, lim=.5): b = raw(s, "4h"); m, n = move(b, 42), move(b, 180); return out(b, "4h", ((m > lim) & (n > lim)).astype(int) - ((m < -lim) & (n < -lim)).astype(int))
def B(s): b = raw(s, "4h"); e = new_extreme(b, 5); return out(b, "4h", np.where(trend4(s, "4h") == e, e, 0))
def C(s): b = raw(s, "1h"); q = trend4(s, "1h"); return out(b, "1h", np.where((btc(s, trend4("BTCUSDT", "1h")) == q) & (btc_day(s) == -q), q, 0))


def place(s):
    b = raw(s, "1h"); hh, ll = lab.highest(b["h"], 168), lab.lowest(b["l"], 168); return 2 * (b["c"] - ll) / (hh - ll) - 1


def D(s, lim=.5, day=-1): b = raw(s, "1h"); p, g = place(s), btc_day(s); return out(b, "1h", ((p > lim) & (g == day)).astype(int) - ((p < -lim) & (g == -day)).astype(int))


def five(s, heavy=False):
    b = raw(s, "1h"); x = lab.htf(b, "1d"); e = lab.ema(x["c"], 50); w = (.161, .0161, .0238) if heavy else (.0864, .0204, .0182)
    return np.nan_to_num(w[0] * place(s) - .0436 * btc_day(s) + .029 * np.nan_to_num(np.sign(lab.up(e - lab.shift(e, 5), x["map"])))
                         + w[1] * np.clip((b["c"] - lab.ema(b["c"], 21)) / b["a"], -3.81, 3.81) - w[2] * np.clip(move(b, 720), -2.29, 2.29))


def E(s, heavy=False): v = five(s, heavy); return out(raw(s, "1h"), "1h", np.where(np.abs(v) >= .1075, np.sign(v), 0))
def F(s, lim=.5): b = raw(s, "1h"); p = place(s); return out(b, "1h", (p > lim).astype(int) - (p < -lim).astype(int))


def shape(tr):
    t = tr[tr.filled & (tr.why != "END")].reset_index(drop=True); v = np.sort(t.net.to_numpy()); n = len(v); y = pd.to_datetime(t.t, unit="ms")
    mon = t.net.groupby(y.dt.to_period("M")).sum(); cum = mon.cumsum(); yr = lambda k: {int(a): round(float(q), 2) for a, q in t.net[k].groupby(y.dt.year[k]).mean().items()}
    print(f"     best 1% of trades = {100 * v[-max(n // 100, 1):].sum() / v.sum():.0f}% of the profit, best 5% = {100 * v[-n // 20:].sum() / v.sum():.0f}%; without the best 5%: {v[:-(n // 20)].mean():+.3f}; "
          f"median {np.median(v):+.2f}; months up {100 * (mon > 0).mean():.0f}%; worst fall {(cum.cummax() - cum).max():.0f}R of {v.sum():.0f}R")
    print("     long by year", yr(t.dir > 0), "short by year", yr(t.dir < 0)); print("     by coin", {s[:-4]: round(float(q), 2) for s, q in t.groupby("sym").net.mean().items()}, flush=True)


if __name__ == "__main__":
    ms = lambda d: int(pd.Timestamp(d, tz="UTC").timestamp() * 1000); GRID = {src: prepared("1h", src) for src in ("1h", "4h")}
    only = [q for q in sys.argv[1:] if not q.startswith("--")]
    A25 = lambda s: A(s, .25)
    ALL = (("A25", A25, "4h", "1h"), ("A25 on the 15m chart", A25, "4h", "15m"), ("A25 on the 5m chart", A25, "4h", "5m"), ("A", A, "4h", "1h"), ("B", B, "4h", "1h"), ("C", C, "1h", "1h"), ("D", D, "1h", "1h"), ("E", E, "1h", "1h"),
           ("E heavy (weights copied wrongly)", lambda s: E(s, True), "1h", "1h"), ("F 7-day range only", F, "1h", "1h"),
           ("F 7-day range only, 4h exits", F, "4h", "1h"), ("F 7-day range only, 15m chart", F, "1h", "15m"), ("F 7-day range only, 5m chart", F, "1h", "5m"))
    keep = {}
    for nm, f, src, tf in ALL:
        if only and not nm.startswith(only[0]):
            continue
        e = {s: f(s) for s in lab.MAJORS}; tr = keep[nm] = lab.one_at_a_time(pd.concat([trade(s, tf, *e[s], src) for s in lab.MAJORS]))
        r = lab.summary(tr); print(f"\n{nm} ({tf} chart, {src} exits): {lab.line(r)}")
        if "--log" in sys.argv:
            lab.trial("ceiling", f"{tf} chart, {nm}", tr, dict(rule=nm, chart=tf, exits=src, stop=3, trail=5), quiet=True)
        k = tr.filled & (tr.why != "END")
        print("      ", sides(tr), list(r["by_year"].values()), f"90% range [{r['lo']:+.3f},{r['hi']:+.3f}] cost {r['cost']:.3f}R stop {100 * tr.riskpct[k].median():.1f}% hold mean {tr.hold_h[k].mean():.0f}h, longest 5% over {tr.hold_h[k].quantile(.95):.0f}h"); shape(tr)
        if tf == "1h":
            for h, (a, b) in {"all": ("2020-01-01", "2025-01-01"), **HALVES}.items():
                say("     " + h, slide(e, GRID[src], ms(a), ms(b), n=100))
    if only:
        sys.exit()
    up = lab.one_at_a_time(pd.concat([trade(s, "1h", *D(s, .5, 1), "1h") for s in lab.MAJORS]))
    print("\nD against the same rule with Bitcoin UP:", lab.diff(keep["D"], up)); print("D against F:", lab.diff(keep["D"], keep["F 7-day range only"])); print("E against F:", lab.diff(keep["E"], keep["F 7-day range only"]))
