"""Last chance for the setups: (1) results by the level that was swept, (2) all facts together. A small model learns on
2020-22 which setups did well and picks the best fifth of 2023-24, which it has never seen. If that does not beat plain
trend filtering, no combination of these facts is worth coding.

    python smartmoney_model.py levels | model
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, load, view
from smartmoney_detail import show, Y23
from smartmoney_filters import mask

FAM = "smartmoney"


def table(e):
    d = e.dir
    x = pd.DataFrame({k: d * e[k] for k in ("tr_1h", "tr_4h", "tr_1d", "mom_1d", "mom_7d", "mom_30d", "btc_tr_4h", "btc_tr_1d", "c_dbias")})
    x["pos7"], x["pos30"] = d * (e.rngpos_7d - .5), d * (e.rngpos_30d - .5)
    for k in ("atr_rank", "bbw_rank", "adx_4h", "eff", "depth", "leg", "gap", "ext_bars", "riskATR", "score", "c_kz", "c_orb", "c_pd", "c_rsi"):
        x[k] = e[k]
    x["sw_vol"], x["room"] = np.log1p(e.sw_vol), np.minimum(e.room * e.atr / e.atr_1h, 6)
    x["ob"], x["weekend"], x["ny"] = e.ob * 1., (e.dow >= 5) * 1., e.hour_utc.between(13, 20) * 1.
    for k in "ABCD":
        x["is_" + k] = (e.trig == k) * 1.
    for k in ("pd", "or", "asia", "lon", "h1", "m15"):
        x["lv_" + k] = (e.trig.isin(["A", "D"]) & (e.sweep == k)) * 1.
    return x.replace([np.inf, -np.inf], np.nan).astype("float32")


def model(tf, exit_):
    from sklearn.linear_model import Ridge
    from sklearn.ensemble import HistGradientBoostingRegressor
    e = load(tf)
    e = e[(e.riskATR >= .4) & (e.riskATR <= 3) & (e.entry_as == "v1")].reset_index(drop=True)
    v = view(e, exit_)
    ok = (v.filled & (v.why != "END")).to_numpy()
    X, y = table(e), v.net.clip(-1.5, 5).to_numpy()
    tr, te = ok & (v.t < Y23 - 14 * 86_400_000).to_numpy(), (v.t >= Y23).to_numpy()
    mu, sd = X[tr].mean(), X[tr].std() + 1e-9
    Z = ((X - mu) / sd).clip(-4, 4).fillna(0)
    r = Ridge(alpha=2000).fit(Z[tr], y[tr])
    g = HistGradientBoostingRegressor(max_depth=3, learning_rate=.03, max_iter=150, min_samples_leaf=300, l2_regularization=50, random_state=1).fit(X[tr], y[tr])
    p = pd.Series(r.predict(Z)).rank(pct=True) / 2 + pd.Series(g.predict(X)).rank(pct=True) / 2
    cut = p[tr].quantile(.8)
    w = pd.Series(r.coef_, X.columns).sort_values(key=abs, ascending=False)
    print(f"\n=== {tf} {exit_}: strongest linear weights (R per standard deviation):", w.head(10).round(3).to_dict())
    q = pd.cut(p[te & ok], [-1] + [p[tr].quantile(z) for z in (.2, .4, .6, .8)] + [2], labels=["worst", "2", "3", "4", "best"])
    print("   2023-24, all signals by predicted quality:", v.net[te & ok].groupby(q, observed=True).agg(["size", "mean"]).round(3).T.to_dict())
    print("   rank correlation prediction-result 2023-24: %.3f" % p[te & ok].corr(v.net[te & ok], method="spearman"))
    best = lab.one_at_a_time(v[te & (p > cut).to_numpy()])
    lab.trial(FAM, f"{tf} {exit_} model picks best fifth, 2023-24", best, dict(tf=tf, exit=exit_, fit="2020-22"))
    show("model, 2023-24", best)
    show("plain trend filter T2, 2023-24", lab.one_at_a_time(v[te & mask(v, 2).to_numpy()]))


if __name__ == "__main__":
    if sys.argv[1] == "levels":
        e = load("15m")
        e = e[(e.riskATR >= .4) & (e.riskATR <= 3) & (e.entry_as == "v1") & e.trig.isin(["A", "D"])]
        v = view(e, "h3_t5h")
        for k in ("pd", "or", "asia", "lon", "h1", "m15"):
            x = v[v.sweep == k]
            tr = lab.one_at_a_time(x)
            lab.trial(FAM, f"15m h3_t5h A+D level swept: {k}", tr, dict(tf="15m", exit="h3_t5h", sweep=k))
            show("", tr)
            print("      against all other levels:", lab.diff(x, v[v.sweep != k]))
    else:
        for tf, x in (("1h", "c3_t5c"), ("15m", "c3_t5c"), ("15m", "h3_t5h"), ("5m", "h3_t5h")):
            model(tf, x)
