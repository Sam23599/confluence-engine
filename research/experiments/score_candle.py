"""A score for every candle, both directions, with no setup needed.   python score_candle.py 1h
Fit on a coarse grid (every 4 hours, long and short of the same candle are two rows), fit years before, judge on the next.
Targets: the move over the next 1, 2 or 3 days in units of its typical size, or gross R of a trade with the wide exit.
Then trade it: whenever the score of a direction is above a limit (a share of the fit-year rows) and nothing is open.
"""
import sys, warnings
from score_core import *
warnings.filterwarnings("ignore")
SAME = ([k for k in ODD if k.startswith(("mom_", "tr_", "d50_", "slope50_", "macdh_", "rsi_", "btc_"))] +
        ["rngpos_1d", "rngpos_7d", "rngpos_30d", "atr_rank", "atr_pct", "adx_1h", "adx_4h", "adx_1d", "btc_atr_rank"])   # same meaning on every chart


def fit(G, cols, target, how, a, m=8):
    y = G[target].to_numpy(float); a = a & np.isfinite(y); ya = np.clip(y[a], *((-2, 6) if target == "gross" else (-3, 3)))
    S = Scaler(G[cols][a]); A, wk = S(G[cols][a]), G["t"].to_numpy()[a] // lab.WEEK
    if how == "trees":
        from sklearn.ensemble import HistGradientBoostingRegressor
        m = HistGradientBoostingRegressor(max_depth=3, learning_rate=.03, max_iter=150, min_samples_leaf=3000, l2_regularization=100).fit(A, ya)
        f, w = (lambda X: m.predict(S(X))), None
    else:
        use = pick(A, ya, wk, cols, m)[0] if how in ("pick", "equal") else np.arange(len(cols))
        w = np.zeros(len(cols)); w[use] = np.sign(cluster_t(A[:, use], ya, wk)[0]) / len(use) if how == "equal" else ridge(A[:, use], ya)
        f = lambda X, w=w: S(X) @ w
    return dict(f=f, w=w, cols=cols, lim=np.quantile(f(G[cols][a]), [.2, .4, .6, .8, .9, .95]))


def walk(G, cols, target, how, show=True, m=8):
    t = G["t"].to_numpy(); M = {}; out = []
    for Y, a, z in folds(t):
        q = M[Y] = fit(G, cols, target, how, a, m)
        o = G.loc[z, ["sym", "tf", "i", "t", "dir", "gross", "net", "filled", "why", "exit_i", "hold_h", "y24", "y48", "y72"]].copy()
        s = q["f"](G[cols][z]); o["bucket"] = 1 + np.searchsorted(q["lim"][:4], s, side="right"); o["s"] = s; out.append(o)
        if how in ("pick", "equal") and show:
            print("     picked before", Y, {c[2:]: round(float(v), 3) for c, v in zip(cols, q["w"]) if v})
    return M, pd.concat(out)


def table(o):
    f = o[o.filled & (o.why != "END")]; wk, yr, b = f["t"].to_numpy() // lab.WEEK, year(f["t"]), f["bucket"].to_numpy(float)[:, None]
    for nm, y in (("2-day move", f["y48"].clip(-3, 3).fillna(0).to_numpy()), ("gross R   ", f["gross"].clip(-2, 6).to_numpy())):
        per = " ".join(f"{cluster_t(b[yr == Y], y[yr == Y], wk[yr == Y])[0][0]:+.3f}" for Y in YEARS)
        sl, t = cluster_t(b, y, wk)
        print(f"     {nm} per fifth {sl[0]:+.3f} (t {t[0]:+.1f}) by year {per} | by fifth " + " ".join(f"{y[f.bucket == k].mean():+.3f}" for k in range(1, 6)))
    print("     net R by fifth " + " ".join(f"{f.net[f.bucket == k].mean():+.3f}" for k in range(1, 6)))


def signals(sym, tf, M, share, cross=False):
    """Candles where the score of a direction is above the limit. share .8/.9/.95 of the fit rows."""
    f = feats.load(sym, tf, columns=COLS); t = f["t"].to_numpy(); yr = year(t); n = len(f); k = {.8: 3, .9: 4, .95: 5}[share]; ev = []
    for Y, m in M.items():
        z = np.flatnonzero((yr == Y) & (np.arange(n) >= lab.WARMUP[tf]) & (t >= lab.START))
        if not len(z): continue
        for d in (1, -1):
            X = signed(f.iloc[z].reset_index(drop=True), np.full(len(z), float(d))).add_prefix("x_")
            s = m["f"](X); on = s >= m["lim"][k]
            if cross: on = on & ~np.concatenate([[False], on[:-1]])
            ev.append(pd.DataFrame(dict(i=z[on], dir=d, s=s[on])))
    ev = pd.concat(ev).sort_values(["i", "s"], ascending=[True, False]).drop_duplicates("i").reset_index(drop=True)
    b = lab.bars(sym, tf); a1h = f["atr_1h"].to_numpy(float)
    w = wide_trades(b, ev["i"].to_numpy(int), ev["dir"].to_numpy(int), a1h); w["s"] = ev["s"]
    return lab.one_at_a_time(w[w.i < len(b["c"]) - 1])


def trade(name, tf, M, share=.9, cross=False, coins=lab.MAJORS):
    tr = pd.concat([signals(s, tf, M, share, cross) for s in coins])
    lab.trial(FAM, f"{tf} candle score {name} top {100 * (1 - share):.0f}%{' cross' if cross else ''}", tr, dict(tf=tf, model=name, share=share, cross=cross, exits="wide", judged="2021-2024 walk-forward"))
    return tr


if __name__ == "__main__":
    tf = sys.argv[1]
    G = pd.read_parquet(os.path.join(TMP, f"grid_{tf}.parquet"))
    X = [c for c in G if c.startswith("x_")]; O = [c for c in X if c[2:] in ODD or c == "x_wick"]; K = ["x_" + c for c in SAME]
    lab.trial(FAM, f"{tf} ordinary candles, both sides, wide exit", lab.one_at_a_time(G[year(G.t) >= 2021].sample(frac=1, random_state=5).drop_duplicates(["sym", "i"])), dict(tf=tf, exits="wide", judged="2021-2024", note="random side every 4 hours"))
    for name, cols, target, how in (("all signed, 2-day move", O, "y48", "ridge"), ("all, gross R", X, "gross", "ridge"),
                                    ("best 8 signed, 2-day move", [c for c in K if c in O], "y48", "pick"), ("best 8, gross R", K, "gross", "pick"),
                                    ("trees, gross R", X, "gross", "trees")):
        print(f"\n-- {name}"); M, o = walk(G, cols, target, how); table(o); trade(name, tf, M)
