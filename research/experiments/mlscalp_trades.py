"""Trade only the strongest walk-forward predictions, buys and sells apart, stop 1.5 U, out after the predicted horizon.

Threshold of each month = the q-quantile of the predictions of all coins over the 365 days before that month.
"""
import sys
from mlscalp_core import *


def thresholds(col, qs):
    """{q: {month: (buy level, sell level)}} from the year before each month, all coins together, every 3rd 5m candle"""
    t, p = [], []
    for s in lab.MAJORS:
        z = load(s, "t")["t"][::3]; v = np.load(os.path.join(TMP, f"pred_{s}.npz"))[col][::3]; k = np.isfinite(v); t.append(z[k]); p.append(v[k])
    t, p = np.concatenate(t), np.concatenate(p); out = {q: {} for q in qs}
    for m in pd.date_range("2020-01-01", "2024-12-01", freq="MS"):
        a = int(m.timestamp() * 1000); k = (t < a) & (t >= a - 365 * 24 * HOUR)
        for q in qs: out[q][m.year * 12 + m.month] = tuple(np.quantile(p[k], [1 - q, q]))
    return out


def picks(C, col, thr, side):
    lim = np.full(C.month.max() + 1, np.nan)
    for m, v in thr.items():
        if m < len(lim): lim[m] = v[0 if side == 1 else 1]
    p = C.pred(col)
    with np.errstate(invalid="ignore"): return (p >= lim[C.month]) if side == 1 else (p <= lim[C.month])


if __name__ == "__main__":
    J = [("5m", "trees", q, x) for q in HOLD for x in (.005, .01, .03)] + [("5m", "ridge", q, .01) for q in HOLD] + [("15m", "trees", q, .01) for q in HOLD]
    TH = {}
    for _, m, q, x in J: TH.setdefault((m, q), set()).add(x)
    TH = {k: thresholds(f"{k[0]}{k[1]}", sorted(v)) for k, v in TH.items()}
    V = [dict(name=f"{tf} {m} {q}h top {100 * x:g}% {'buy' if s == 1 else 'sell'}", tf=tf, side=s, hold=q, model=m, q=x,
              sig=partial(picks, col=f"{m}{q}", thr=TH[m, q][x], side=s)) for s in (1, -1) for tf, m, q, x in J]
    R = go(V); pd.to_pickle(R, os.path.join(TMP, "trades_top.pkl"))
