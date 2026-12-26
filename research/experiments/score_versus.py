"""Does the candle score add anything to a plain breakout, and do v1's triggers add anything to the score?
    python score_versus.py 1h      walk-forward, judged 2021-2024, same wide exit for everything
"""
import sys
from score_candle import *

def breakouts(sym, tf, n, trend):
    """Close beyond the highest high / lowest low of the n candles before it; optionally only with the 4-hour trend."""
    b = lab.bars(sym, tf); f = feats.load(sym, tf, columns=["t", "atr_1h", "tr_4h"]); c = b["c"]
    hh, ll = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
    d = np.where(c > hh, 1, np.where(c < ll, -1, 0)); tr = f["tr_4h"].to_numpy(float)
    ok = (d != 0) & (b["t"] >= lab.START) & (np.arange(len(c)) >= lab.WARMUP[tf])
    if trend: ok &= d * tr >= 0.9
    i = np.flatnonzero(ok); i = i[i < len(c) - 1]
    return wide_trades(b, i, d[i], f["atr_1h"].to_numpy(float))


def add_score(tr, tf, M):
    """Score of each trade's own direction, from the model fitted on the years before it, and its fifth."""
    out = []
    for sym, q in tr.groupby("sym"):
        f = feats.load(sym, tf, columns=COLS).iloc[q["i"].to_numpy(int)].reset_index(drop=True)
        X = signed(f, q["dir"].to_numpy(float)).add_prefix("x_"); yr = year(q["t"]); q = q.copy(); q["s"] = np.nan; q["bucket"] = 0
        for Y, m in M.items():
            z = yr == Y
            if z.any():
                s = m["f"](X[z]); q.loc[q.index[z], "s"] = s; q.loc[q.index[z], "bucket"] = 1 + np.searchsorted(m["lim"][:4], s, side="right")
        out.append(q[q["bucket"] > 0])
    return pd.concat(out)


def by_bucket(o, label):
    f = o[o.filled & (o.why != "END")]; y, wk = f["gross"].clip(-2, 6).to_numpy(), f["t"].to_numpy() // lab.WEEK
    sl, t = cluster_t(f["s"].to_numpy()[:, None] / f["s"].std(), y, wk)
    print(f"   {label}: gross R per 1 sd of score {sl[0]:+.3f} (t {t[0]:+.1f}) | fifth: n, gross, net  " +
          "  ".join(f"{k}: {(f.bucket == k).sum()}, {f.gross[f.bucket == k].mean():+.3f}, {f.net[f.bucket == k].mean():+.3f}" for k in range(1, 6)))


if __name__ == "__main__":
    tf = sys.argv[1]; n = {"1h": 120, "15m": 480, "5m": 1440}[tf]                 # five days on every chart
    G = pd.read_parquet(os.path.join(TMP, f"grid_{tf}.parquet")); K = ["x_" + c for c in SAME]
    M, _ = walk(G, [c for c in K if c[2:] in ODD], "y48", "pick", show=False)
    late = lambda t: t[year(t.t) >= 2021]
    for trend in (0, 1):
        q = pd.concat([breakouts(s, tf, n, trend) for s in lab.MAJORS])
        if trend: lab.trial(FAM, f"{tf} breakout {n} candles, trend 4h={trend}, 2020-2024", lab.one_at_a_time(q), dict(tf=tf, n=n, trend=trend))
        o = add_score(late(q), tf, M); by_bucket(o, f"all breakouts, trend={trend}")
        lab.trial(FAM, f"{tf} breakout {n}, trend 4h={trend}, 2021-2024", lab.one_at_a_time(o), dict(tf=tf, n=n, trend=trend))
        lab.trial(FAM, f"{tf} breakout {n}, trend 4h={trend}, score top fifth", lab.one_at_a_time(o[o.bucket == 5]), dict(tf=tf, n=n, trend=trend, score="best 8 signed"))
    e = pd.read_parquet(os.path.join(TMP, f"ev_{tf}.parquet")); w = view(e, "w"); w = late(w[w.why != "END"])
    o = add_score(w, tf, M); by_bucket(o, "v1 setups")
    lab.trial(FAM, f"{tf} v1 setups, candle score top fifth", lab.one_at_a_time(o[o.bucket == 5]), dict(tf=tf, score="best 8 signed"))
    trade("best 8 signed, 2-day move", tf, M, .8)
