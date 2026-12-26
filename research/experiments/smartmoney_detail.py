"""Helpers: split one variant by half, side, year and coin; and a control on price paths without any edge."""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab

Y23 = int(pd.Timestamp("2023-01-01", tz="UTC").timestamp() * 1000)


def split(tr):
    """tr = trades after one_at_a_time. Net R per trade in each half, long, short, by year; coins positive in each half."""
    t = tr[tr.filled & (tr.why != "END")]
    m = lambda x: round(float(x.net.mean()), 3) if len(x) else np.nan
    a, b = t[t.t < Y23], t[t.t >= Y23]
    y = pd.to_datetime(t.t, unit="ms").dt.year
    pos = lambda x: f"{int((x.groupby('sym').net.mean() > 0).sum())}/{x.sym.nunique()}"
    return dict(h1=m(a), h2=m(b), long=m(t[t.dir == 1]), short=m(t[t.dir == -1]), long_h1=m(a[a.dir == 1]), short_h1=m(a[a.dir == -1]),
                long_h2=m(b[b.dir == 1]), short_h2=m(b[b.dir == -1]), coins_h1=pos(a), coins_h2=pos(b),
                year={int(k): round(float(v), 2) for k, v in t.groupby(y).net.mean().items()},
                n_year={int(k): int(v) for k, v in t.groupby(y).size().items()},
                med=round(float(t.net.median()), 2), top5=round(float(t.net.sort_values().iloc[:-max(len(t) // 20, 1)].mean()), 3))


def show(name, tr):
    s = split(tr)
    print(f"   {name:34s} H1 {s['h1']:+.3f} (L {s['long_h1']:+.3f} S {s['short_h1']:+.3f}, {s['coins_h1']})  H2 {s['h2']:+.3f} (L {s['long_h2']:+.3f} "
          f"S {s['short_h2']:+.3f}, {s['coins_h2']})  years {s['year']}  without best 5%: {s['top5']:+.3f}", flush=True)
    return s


def shuffled(b, seed):
    """Same candles in random order of 4-hour blocks: volatility and candle shapes stay, trends do not."""
    k = 4 * 3_600_000 // b["step"]
    n = len(b["c"]) // k * k
    rng = np.random.default_rng(seed)
    p0 = np.concatenate([[b["o"][0]], b["c"][:-1]])
    r = {x: np.log(b[x][:n] / p0[:n]) for x in "ohlc"}
    sgn = np.repeat(rng.choice([1, -1], n // k), k)                      # flip whole blocks, volatility order kept
    c = np.cumsum(sgn * r["c"])
    base = np.concatenate([[0], c[:-1]])
    hi, lo = np.where(sgn == 1, r["h"], -r["l"]), np.where(sgn == 1, r["l"], -r["h"])
    q = {x: b[x][:n] for x in ("t", "v", "qv", "n", "tb")}
    q.update(o=np.exp(base + sgn * r["o"]), h=np.exp(base + hi), l=np.exp(base + lo), c=np.exp(c), sym=b["sym"], tf=b["tf"], step=b["step"])
    return q
