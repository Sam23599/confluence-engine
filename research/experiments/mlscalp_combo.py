"""Best case for any score: size of the fall PLUS the walk-forward model's own prediction, in the strict daily uptrend, against the size alone
at the same number of trades. The weight is fitted on 2020-2022 trades only. Also prints the straight-line weights of the few readings that
kept both halves (fall of the last hour, Bitcoin's daily trend, size of the coin's daily range), again from 2020-2022 only."""
from mlscalp_final import halves
from mlscalp_ontop import *


def add_model(T):
    for d in T.d:
        p = np.load(os.path.join(TMP, f"pred_{d['sym']}.npz")); a = load(d["sym"], "t", "X", "names"); k = np.searchsorted(a["t"], d["t"]); d["m1"], d["m4"] = (np.nan_to_num(p[c][k], nan=-9.0) for c in ("trees1", "trees4"))
        d["lnd"] = np.log(np.clip(np.nan_to_num(a["X"][k, a["names"].index("d_pct")], nan=1.0), 1, 30))
    return T


def versus(T, name, f, K, gate=UP, log=True, **p):
    ref = T.trades(lambda d: UP(d) & (S0(d) >= K)); m = T.match(f, gate, len(ref)); tr = T.trades(lambda d: gate(d) & (f(d) >= m)); s = lab.trial("mlscalp", f"{T.tf} {name}, as many as plain {K}", tr, dict(threshold=round(m, 3), **p), quiet=True); e = lab.summary(tr, "edge", boot=0)
    print(f"  {T.tf} {name:34s} thr {m:5.2f} n {s['n']} win {s['win']:.1f} net {s['net']:+.3f} t {s['t']:+.1f} edge {e['net']:+.3f} | vs plain {K}: {halves(tr, ref)}", flush=True); return tr


if __name__ == "__main__":
    T = add_model(Table("5m")); q, _ = rows(lambda d: UP(d) & (S0(d) >= .8), T); y = pd.to_datetime(q.t, unit="ms").dt.year.to_numpy(); k = y <= 2022; v = np.minimum(q.net, 4).to_numpy(); wk = np.unique(q.t[k] // lab.WEEK, return_inverse=True)[1]
    fit = lambda *c: ols(np.column_stack([np.nan_to_num(x[k]) for x in c]), v[k], wk); show_ = lambda n, r: print("  2020-22 fit:", " ".join(f"{a} {w:+.3f} (t {t:+.1f})" for a, w, t in zip(n, r[0][1:], r[1][1:])))
    r1 = fit(q.fall, q.m1); show_(["fall", "model 1h"], r1); r2 = fit(q.fall, q.m1, q.m4); show_(["fall", "model 1h", "model 4h"], r2)
    show_(["fall4", "fall1", "btc trend", "ln daily range %"], fit(q.fall, -q.mv_1h, q.btc_tr_1d, np.log(q.d_pct)))
    show_(["fall4", "fall1", "btc trend", "ln daily range %", "log2 volume 15m", "fall 24h"], fit(q.fall, -q.mv_1h, q.btc_tr_1d, np.log(q.d_pct), np.log2(q.vol_15m.clip(.1, 64)), -q.mv_24h))
    a = r1[0][2] / r1[0][1]; print(f"  weight of the model against one daily ATR of fall: {a:.2f}")
    for K in (1.0, 1.25): versus(T, "fall + 1h model", lambda d: S0(d) + a * d["m1"], K, weight=round(a, 3))
