"""Frequency only (no results): how often other definitions of a fast fall fire in a daily uptrend, so that they can be compared
with 'fell 1.0 daily ATR within 4 hours' at the same number of trades."""
from reversal_run import *


def fall(d, b, kind, hrs):
    """Size of the fall in daily ATRs. 'chg': close now against the close hrs ago. 'dd': close now against the highest high of the last hrs."""
    c, h, D1 = b["c"], b["h"], lab.shift(d["atr_1d"].to_numpy(float), 1); n = hours(b["tf"], hrs)
    return ((lab.shift(c, n) if kind == "chg" else lab.highest(h, n)) - c) / D1


def job(sym):
    out = {}
    for tf in ("5m", "15m", "1h"):
        d, b, ok = load(sym, tf); yrs = ok.sum() * b["step"] / (365.25 * 86_400_000); up = trend_mask(d, 1, "up1d"); rows = []
        for kind, hrs in (("chg", 1), ("chg", 2), ("chg", 4), ("chg", 8), ("chg", 24), ("dd", 4), ("dd", 8), ("dd", 24)):
            x = fall(d, b, kind, hrs)
            for k in (.5, .6, .7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2):
                last, n = -10 ** 9, 0
                for i in np.flatnonzero((x >= k) & ok & up):
                    if i - last >= hours(tf, 12): n += 1; last = i
                rows.append(dict(tf=tf, kind=kind, hrs=hrs, k=k, n=n / yrs))
        out[tf] = pd.DataFrame(rows); del d, b; gc.collect()
    return out


if __name__ == "__main__":
    r = pd.concat(collect(job).values())
    print(r.groupby(["tf", "kind", "hrs", "k"]).n.mean().round(0).unstack("k").to_string())
