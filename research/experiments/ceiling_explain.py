"""Which readings carry the tree model's signal?   python experiments/ceiling_explain.py 1h|15m

1. Shuffle one group of readings at a time (within the test year) and see how much of the rank correlation is lost.
2. Same for single readings.
3. Average prediction by decile of the most important readings, long side only shown (the short side is its mirror).
"""
import pickle, sys
import numpy as np
import pandas as pd
from ceiling_data import *
from ceiling_model import odd, trees, Ridge
import __main__
__main__.Ridge = Ridge

GROUPS = {
    "last 1-4 hours": ["mom_1h", "mom_4h", "rsi2", "body", "wick", "bbp", "rngpos_20", "macd_h", "rsi14", "d_open4h", "d_ema21", "macdh_1h", "rsi_1h"],
    "last 1-3 days": ["mom_1d", "mom_3d", "d_ema50", "slope_ema21", "slope_ema50", "rngpos_55", "rngpos_1d", "tr_1h", "d50_1h", "slope50_1h", "macdh_4h", "rsi_4h", "bias1"],
    "last 1-2 weeks": ["mom_7d", "rngpos_7d", "d_ema200", "slope_ema200", "tr_4h", "d50_4h", "slope50_4h", "bias4"],
    "last month+": ["mom_30d", "rngpos_30d", "tr_1d", "d50_1d", "slope50_1d", "macdh_1d", "rsi_1d", "dbias"],
    "bitcoin": [k for k in NAMES if k.startswith("btc_")],
    "strength against bitcoin": ["rs_4h", "rs_1d", "rs_7d"],
    "session and swing levels": [k for k in NAMES if k.startswith(("mid_", "width_"))],
    "volatility": ["atr_pct", "atr_rank", "atr_fast_slow", "bbw_rank", "range_atr"],
    "volume": ["vol_ratio", "vol_ratio_1d"],
    "trend strength": ["adx", "eff", "adx_1h", "adx_4h", "adx_1d"],
    "clock": ["hour_utc", "dow"],
}
YEARS = range(2020, 2025)


def sample(tf, step):
    parts = []
    for s in lab.MAJORS:
        b, a, X = matrix(s, tf); Y = outcomes(b, a)
        k = np.arange(max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START))), len(a), step)
        parts.append((X[k], Y[k], b["t"][k]))
    return [np.concatenate(q) for q in zip(*parts)]


if __name__ == "__main__":
    tf = sys.argv[1]
    models = pickle.load(open(f"{TMP}/models_{tf}.pkl", "rb"))
    X, Y, t = sample(tf, 7 if tf == "1h" else 29)
    yr = pd.to_datetime(t, unit="ms").year.to_numpy(); rng = np.random.default_rng(3)
    ix = {k: j for j, k in enumerate(NAMES)}

    def score(j, h, cols=None):
        """rank correlation over 2020-2024 with the readings `cols` shuffled inside each year"""
        p = np.empty(len(X))
        for y in YEARS:
            k = yr == y; Z = X[k]
            if cols:
                Z = Z.copy(); q = rng.permutation(len(Z)); Z[:, cols] = Z[q][:, cols]
            p[k] = odd(models[y, h, "trees"], Z)
        return rank_corr(p, Y[:, j], t)[0], p

    print("rows", len(X))
    for j, h in enumerate(HORIZONS):
        base, p = score(j, h)
        print(f"\n== {tf} {h}: rank correlation {base:+.4f}; what is left after shuffling a group")
        for g, cols in sorted(((g, [ix[c] for c in v]) for g, v in GROUPS.items()), key=lambda q: score(j, h, q[1])[0]):
            print(f"   {g:28s} {score(j, h, cols)[0]:+.4f}")
        loss = pd.Series({k: base - score(j, h, [ix[k]])[0] for k in NAMES}).sort_values(ascending=False)
        print("   single readings, loss:", " ".join(f"{k}:{v:+.4f}" for k, v in loss.head(14).items()))
        r = pd.Series({k: pd.Series(p).corr(pd.Series(X[:, ix[k]]), method="spearman") for k in NAMES[:N_DIR]}).sort_values(key=abs, ascending=False)
        print("   prediction moves with:", " ".join(f"{k}:{v:+.2f}" for k, v in r.head(14).items()))
