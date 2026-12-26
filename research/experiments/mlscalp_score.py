"""The transparent score in its last form, in the strict daily uptrend (all daily values from the last closed day):

    score = fall over 4 hours + fall over 1 hour (both in daily ATRs) + half of Bitcoin's daily trend (-1 to +1, average of three signs:
            close - EMA50, EMA20 - EMA50, close - EMA200) + half of ln(daily ATR in % of price)

Weights are the rounded 2020-2022 fit of mlscalp_combo.py. Compared with the plain fall at the same number of trades, inside each coin too:
"same coins" gives the plain rule the score's own number of trades per coin, so that favouring lively coins cannot help the score.
"""
from mlscalp_combo import *

SCORE = lambda d: S0(d) + F(d, "1h") + .5 * np.nan_to_num(d["btc_tr_1d"]) + .5 * d["lnd"]


def same_coins(T, tr):
    """plain rule with a threshold per coin that gives the score's number of trades in that coin"""
    L, keep = [], T.d
    for d in keep:
        n = int((tr.sym == d["sym"]).sum())
        if not n: continue
        T.d = [d]; k = T.match(S0, UP, n); L.append(T.trades(lambda x: UP(x) & (S0(x) >= k)))
    T.d = keep; return pd.concat(L, ignore_index=True)


if __name__ == "__main__":
    for tf, Ks in (("5m", (1.0, 1.25)), ("15m", (1.0,))):
        T = add_model(Table(tf))
        for K in Ks:
            tr = versus(T, "score4", SCORE, K); r = same_coins(T, tr); print("      same coins, plain:", halves(tr, r)); print("      by coin", " ".join(f"{s[:-4]}{g.net.mean():+.2f}({len(g)})" for s, g in tr.groupby("sym")))
    T = Table("5m"); T = add_model(T); m = T.match(SCORE, UP, 1239); T = add_model(Table("5m", y0=2018, y1=2019)); tr = T.trades(lambda d: UP(d) & (SCORE(d) >= m)); s = lab.trial("mlscalp", "5m 2018-19 score4", tr, dict(threshold=round(m, 3))); p = T.trades(lambda d: UP(d) & (S0(d) >= 1)); print("      plain fall >= 1 there: n", len(p), f"net {p.net.mean():+.3f}", lab.diff(tr, p))
