"""Last diagnostics, slices of trades already counted: (1) once the size of the fall is known, do the models add anything? (2) are the model's
buys after a rise and its sells spread over many weeks or bunched in a few? (3) fall episodes on the 15m chart."""
from mlscalp_check import *
from mlscalp_fit import ols

if __name__ == "__main__":
    T = Table("5m"); L = []
    for d, i in T.take(lambda d: UP(d) & (S0(d) >= .8)):
        p = np.load(os.path.join(TMP, f"pred_{d['sym']}.npz")); t5 = load(d["sym"], "t")["t"]; k = np.searchsorted(t5, d["t"][i])
        L.append(pd.DataFrame(dict(t=d["t"][i], net=np.minimum(d["net"][i], 4), fall=S0(d)[i], **{c: p[c][k] for c in ("trees1", "trees2", "trees4", "trees8", "ridge4")})))
    q = pd.concat(L).dropna(); y = pd.to_datetime(q.t, unit="ms").dt.year.to_numpy(); z = lambda x: (x - x.mean()) / x.std()
    print(f"(1) plain fall >= .8 trades: {len(q)}. Result = a + b x fall size + c x model prediction, both in standard deviations, t by weeks")
    for c in ("trees1", "trees2", "trees4", "trees8", "ridge4"):
        o = []
        for k in (np.ones(len(q), bool), y <= 2022, y >= 2023):
            X = np.column_stack([z(q.fall[k]), z(q[c][k])]); w, tt = ols(X, q.net[k].to_numpy(), np.unique(q.t[k] // lab.WEEK, return_inverse=True)[1]); o.append(f"size {w[1]:+.3f} (t {tt[1]:+.1f}) model {w[2]:+.3f} (t {tt[2]:+.1f})")
        print(f"    {c}: all {o[0]} | 2020-22 {o[1]} | 2023-24 {o[2]}")
    print("(2) the model's trades that are not falls")
    R = pd.read_pickle(os.path.join(TMP, "trades_top.pkl"))
    for n in ("5m trees 1h top 0.5% buy", "5m trees 4h top 0.5% buy", "15m trees 4h top 1% buy", "5m trees 4h top 1% sell"):
        t = R[n]; t = t[t.filled & (t.why != "END")]; H4 = []
        for s, g in t.groupby("sym"):
            a = load(s, "t", "X", "names"); g = g.copy(); g["mv"] = a["X"][np.searchsorted(a["t"], g.t + lab.STEP[g.tf.iloc[0]] - 300_000), a["names"].index("mv_4h")]; H4.append(g)
        t = pd.concat(H4); t = t[(t.mv * t.dir > 0) & ((t.state == 2) if t.dir.iloc[0] > 0 else True)]; yy = pd.to_datetime(t.t, unit="ms").dt.year; w = t.groupby(t.t // lab.WEEK).net.sum().sort_values(ascending=False); cut_ = t[~(t.t // lab.WEEK).isin(w.index[:5])]
        print(f"    {n}, price already moving our way{', daily uptrend' if t.dir.iloc[0] > 0 else ''}: n {len(t)} net {t.net.mean():+.3f} edge {t.edge.mean():+.3f} | " + " ".join(f"{v}:{t.net[yy == v].mean():+.2f}({(yy == v).sum()})" for v in range(2020, 2025)) + f" | weeks {len(w)}, best 5 give {w.iloc[:5].sum():+.0f}R of {t.net.sum():+.0f}R, without them {cut_.net.mean():+.3f}")
    T = Table("15m"); tr = T.trades(PLAIN).sort_values(["sym", "t"]); new = (tr.sym != tr.sym.shift()) | (tr.t - tr.t.shift() > 5 * HOUR); tr["ep"] = new.cumsum(); g = tr.groupby("ep").net.agg(["size", "sum"])
    print(f"(3) 15m plain fall >= 1: episodes {len(g)}, whole episode {g['sum'].mean():+.2f}R, won {100 * (g['sum'] > 0).mean():.0f}%, worst {g['sum'].min():+.1f}R; by entry number", " ".join(f"#{a}: {x.net.mean():+.2f} (n{len(x)})" for a, x in tr.groupby(np.minimum(tr.groupby("ep").cumcount() + 1, 4))))
