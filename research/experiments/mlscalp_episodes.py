"""Two loose ends. (1) One-hour trades: do the model's picks beat the plain fall at the same number of trades and the same exits?
(2) Episodes: a fall episode = all entries of one coin that follow each other within 5 hours. How many entries, what does the whole episode
earn, and what is left for a trader who takes one entry only, at different depths?"""
from mlscalp_check import *
from mlscalp_design import RW


def model_uptrend_falls():
    """model's 1h buys (already counted) that were taken in a strict uptrend after a 4h fall of at least 0.8"""
    t = pd.read_pickle(os.path.join(TMP, "trades_top.pkl"))["5m trees 1h top 0.5% buy"]; t = t[t.filled & (t.why != "END") & (t.state == 2)]; L = []
    for s, g in t.groupby("sym"):
        z = load(s, "t", "X", "names"); L.append(g[z["X"][np.searchsorted(z["t"], g.t), z["names"].index("mv_4h")] <= -.8])
    return pd.concat(L)


if __name__ == "__main__":
    T1 = Table("5m", hold=1); m = model_uptrend_falls(); print(text("model 1h picks, uptrend, fall >= .8", m))
    for nm, f in (("plain fall 4h", S0), ("4h + 1h + 15m fall", RW)):
        k = T1.match(f, UP, len(m)); tr = log(f"5m hold 1h {nm} >= {k:.2f}, as many", T1.trades(lambda d: UP(d) & (f(d) >= k)), hold=1, k=round(k, 3)); q = lab.diff(m, tr); print(f"      model minus this: {q['diff']:+.3f} [{q['lo']:+.2f},{q['hi']:+.2f}]")
    T = Table("5m"); print()
    for K in (1.0, 1.25, 1.5):
        r = lambda d: UP(d) & (S0(d) >= K); tr = T.trades(r).sort_values(["sym", "t"]); new = (tr.sym != tr.sym.shift()) | (tr.t - tr.t.shift() > 5 * HOUR); tr["ep"] = new.cumsum(); g = tr.groupby("ep").agg(n=("net", "size"), r=("net", "sum"), t=("t", "first"), sym=("sym", "first"))
        first = tr[new]; y = pd.to_datetime(g.t, unit="ms").dt.year
        print(f"fall >= {K}: episodes {len(g)}, entries per episode " + " ".join(f"{a}:{(g.n == a).mean() * 100:.0f}%" for a in (1, 2, 3, 4)) + f" 5+:{(g.n >= 5).mean() * 100:.0f}% most {g.n.max()} | whole episode {g.r.mean():+.2f}R (20-22 {g.r[y <= 2022].mean():+.2f}, 23-24 {g.r[y >= 2023].mean():+.2f}), won {100 * (g.r > 0).mean():.0f}%, worst {g.r.min():+.1f}R, 5% worst {g.r.quantile(.05):+.1f}R | first entry only {first.net.mean():+.2f}R")
        print("      by entry number:", " ".join(f"#{a}: {x.net.mean():+.2f}R (n{len(x)})" for a, x in tr.groupby(np.minimum(tr.groupby("ep").cumcount() + 1, 5))))
        if K > 1: log(f"5m plain fall >= {K}, one entry per 4h", locked(T, r), k=K, lock=4)
