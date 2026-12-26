"""FAST-FALL BUY: the final rule, written the way a chart script sees it, plus the checks that matter.

Rule (long only), read at the close of a chart candle and filled at the next open:
  1. Daily uptrend, from the last daily candle that closed before this chart candle opened:
     close > EMA(50), close > EMA(200) and EMA(20) > EMA(50).
  2. Fast fall: close[4 hours ago] - close >= K x ATR(14, daily). K = 1.0. (48 candles back on 5m, 16 on 15m, 4 on 1h.)
  3. No open position in this coin on this chart.
  Stop: signal close - 1.5 x ATR(14, 1 hour), from the last 1-hour candle that closed before this chart candle opened.
  Exit: at the close of the candle that is 4 hours after the entry candle. No target.

    python reversal_final.py        final numbers, late entries with the stop measured from the late entry, concentration, v1 link
"""
from functools import partial
from reversal_common import *


def setup(d, b, k=1.0, stop=1.5, late=0, trend="strict"):
    c = b["c"]; n = hours(b["tf"], 4)
    D1, U, T = (lab.shift(d[x].to_numpy(float), 1) for x in ("atr_1d", "atr_1h", "tr_1d"))     # last value known when the candle opened
    ok = np.zeros(len(c), bool); ok[max(lab.WARMUP[b["tf"]], int(np.searchsorted(b["t"], lab.START))):-12] = True
    i = np.flatnonzero(ok & (T > .9) & (lab.shift(c, n) - c >= k * D1))
    return pd.DataFrame(dict(i=i + late, dir=1, sl=c[i + late] - stop * U[i + late])), U


def exits(tf, h=4): return lab.Exits(tp1R=0, f1=0, tp2R=0, max_bars=hours(tf, h))


def v1_part(d, b, sym, tf):
    """v1's own setups (its filters and exits), split by what price did in the last 4 hours."""
    ev = pd.read_parquet(os.path.join(lab.CACHE, f"v1_discovery_{tf}.parquet"), filters=[("sym", "==", sym)])
    ev = ev[(ev.riskATR >= .4) & (ev.riskATR <= 3) & (ev["t"] >= lab.START) & ev.ref.notna()]
    tr = lab.simulate(b, ev, lab.Exits()); tr = tr[lab.COST / tr.riskpct <= .35]
    mv, T = d["mv4"].to_numpy(float)[tr.i], d["tr_1d"].to_numpy(float)[tr.i]
    return {f"v1 {tf} buys after a 4h fall >= .5 daily ATR, day up": tr[(tr.dir == 1) & (mv <= -.5) & (T > 0)],
            f"v1 {tf} sells after a 4h rise >= .5 daily ATR": tr[(tr.dir == -1) & (mv >= .5)]}


def job(sym):
    out = {}
    for tf in ("5m", "15m", "1h"):
        d, b, _ = load(sym, tf)
        for late in ((0, 1, 3) if tf == "5m" else (0, 1) if tf == "15m" else (0,)):
            ev, U = setup(d, b, late=late)
            out[f"FINAL {tf}" + (f" entered {late} candles late" if late else "")] = lab.one_at_a_time(lab.simulate(b, ev, exits(tf), atr_series=U))[KEEP]
        if tf != "1h":
            for k, t in v1_part(d, b, sym, tf).items(): out[k] = lab.one_at_a_time(t)[KEEP]
        del d, b; gc.collect()
    return out


if __name__ == "__main__":
    R = collect(job); pd.to_pickle(R, f"{OUT}/final.pkl")
    for k, tr in R.items():
        lab.trial("reversal", k, tr, dict(k=1.0, stop_U=1.5, hold_h=4, trend="strict daily") if k.startswith("FINAL") else dict(v1=True))
        t = tr[tr.filled & (tr.why != "END")]; y = pd.to_datetime(t.t, unit="ms").dt.year
        print("      ", split(tr), "|", " ".join(f"{q}:{t[y == q].net.mean():+.2f}({(y == q).sum()})" for q in range(2020, 2025)))
        if not k.startswith("FINAL"): continue
        ret = 100 * t.net * t.riskpct; wk = t.t // lab.WEEK; s = t.groupby(wk).net.sum(); z = s.sort_values(ascending=False)
        cut = lambda n: t[~wk.isin(z.index[:n])].net.mean()
        print(f"       per trade {ret.mean():+.2f}% of price after costs (median {ret.median():+.2f}%), stop {100 * t.riskpct.median():.1f}% away, stopped out {100 * (t.why == 'SL').mean():.0f}%;"
              f" at 0.25% cost {(t.gross - .0025 / t.riskpct).mean():+.3f} R, at 0.40% {(t.gross - .0040 / t.riskpct).mean():+.3f} R")
        print(f"       weeks traded {len(s)}, weeks up {100 * (s > 0).mean():.0f}%, worst week {s.min():+.1f} R, best {s.max():+.1f} R (all coins together); without the best 5 / 10 / 20 weeks {cut(5):+.3f} / {cut(10):+.3f} / {cut(20):+.3f}")
        print("      ", " ".join(f"{a[:-4]}:{v:+.2f}({n})" for a, v, n in t.groupby("sym").net.agg(["mean", "size"]).itertuples()))
