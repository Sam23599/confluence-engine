"""Is there anything beyond the fast-fall buy? The model's strongest trades split by what price had done before each of them.

"fall" groups use the move over 4 hours in daily ATRs at the signal candle: big (at least 0.8), medium (0.4 to 0.8), none (less than
0.4 down), each with the daily trend. No new variants here: only slices of trades already counted by mlscalp_trades.py.
"""
from mlscalp_core import *


def tag(tr):
    out = []
    for s, g in tr.groupby("sym"):
        z = load(s, "t", "X", "names"); k = np.searchsorted(z["t"], g.t + lab.STEP[g.tf.iloc[0]] - 300_000); g = g.copy()
        for c in ("mv_1h", "mv_4h", "mv_24h", "tr_1d", "vol_1h", "btc_4h"): g[c] = z["X"][k, z["names"].index(c)]
        out.append(g)
    return pd.concat(out)


def cell(g):
    if len(g) < 30: return f"n={len(g)}"
    e = lab.summary(g, "edge", boot=0); s = lab.summary(g, boot=0)
    return f"n={s['n']:5d} net {s['net']:+.3f} (t {s['t']:+.1f}) edge {e['net']:+.3f} (t {e['t']:+.1f})"


if __name__ == "__main__":
    R = pd.read_pickle(os.path.join(TMP, "trades_top.pkl"))
    for n in ("5m trees 1h top 0.5% buy", "5m trees 2h top 0.5% buy", "5m trees 4h top 0.5% buy", "5m trees 4h top 1% buy", "5m trees 1h top 0.5% sell", "5m trees 4h top 1% sell", "15m trees 4h top 1% sell"):
        t = tag(R[n]); t = t[t.filled & (t.why != "END")]; d = t.dir.iloc[0]; m = -t.mv_4h * d; up = t.tr_1d * d > .9; print("\n" + n, " (move before = against the trade, over 4h)")
        for a, k in (("big >= .8", m >= .8), ("medium .4-.8", (m >= .4) & (m < .8)), ("small 0-.4", (m >= 0) & (m < .4)), ("none, price came our way", m < 0)):
            print(f"   {a:26s} with the daily trend: {cell(t[k & up]):60s} | otherwise: {cell(t[k & ~up])}")
