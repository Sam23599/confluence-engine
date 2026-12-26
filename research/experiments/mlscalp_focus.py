"""Second microscope: models that only ever see falls. Can 49 readings pick better falls than the size of the fall alone?

Training candles: down 0.4 daily ATR in 1h, or 0.6 in 4h, or 1.2 in 24h, any trend, every second 5m candle. Target: result of a buy with
stop 1.5 U and 4-hour exit, capped at +4 R. Walk-forward by year with a 7-day gap (2018 onwards, tested 2020-2024). In each test year
the model takes as many trades as the plain fast fall took that year (the count is matched, never the result).
Also prints which readings the model leans on, by shuffling them inside the fall candles only.
"""
from sklearn.ensemble import HistGradientBoostingRegressor
from mlscalp_core import *
from mlscalp_fast import greedy


def fall_state(X, ix): return (X[:, ix("mv_1h")] <= -.4) | (X[:, ix("mv_4h")] <= -.6) | (X[:, ix("mv_24h")] <= -1.2)


if __name__ == "__main__":
    D = []; names = load("BTCUSDT", "names")["names"]; ix = names.index
    for s in lab.MAJORS:
        C = Coin(s, "5m"); b, U = C.b, C.U; f = np.isfinite(U) & np.isfinite(C.D); i = np.arange(len(U))
        r = lab.simulate(b, pd.DataFrame(dict(i=i, dir=1, sl=b["c"] - STOP * np.where(f, U, 1e-9))), exits(b, 4), atr_series=U)
        k = np.flatnonzero(valid(b) & f & fall_state(C.X, ix) & r.filled.to_numpy() & (r.why != "END").to_numpy())
        D.append(dict(sym=s, i=k, t=C.t[k], X=C.X[k], net=r.net.to_numpy()[k], gross=r.gross.to_numpy()[k], ex=r.exit_i.to_numpy()[k], T=C.T[k], yard=C.yard(4, 1, STOP)[k], riskpct=r.riskpct.to_numpy()[k], hold=r.hold_h.to_numpy()[k])); del C
    print("fall candles", sum(len(d["i"]) for d in D), flush=True)
    cat = lambda c, step=1: np.concatenate([d[c][::step] for d in D]); X, v, t = cat("X", 2), np.minimum(cat("net", 2), 4), cat("t", 2)
    def take(score, thr):
        L = []
        for d, sc in zip(D, score):
            with np.errstate(invalid="ignore"): k = np.flatnonzero(sc >= thr(d))
            if not len(k): continue
            ex = np.zeros(d["i"].max() + 1, np.int64); ex[d["i"]] = d["ex"]; k = k[greedy(d["i"][k], ex)]
            L.append(pd.DataFrame(dict(sym=d["sym"], tf="5m", i=d["i"][k], t=d["t"][k], dir=1, gross=d["gross"][k], net=d["net"][k], yard=d["yard"][k], edge=d["net"][k] - d["yard"][k], filled=True, why="TIME", exit_i=d["ex"][k], hold_h=d["hold"][k], riskpct=d["riskpct"][k], T=d["T"][k])))
        return pd.concat(L, ignore_index=True)
    inyear = lambda d, y: (d["t"] >= year_start(y)) & (d["t"] < year_start(y + 1))
    P = {"trees": [np.full(len(d["i"]), np.nan) for d in D], "trees, uptrend only": None}; M = {}
    for y in range(2020, 2025):
        k = t + 11 * 24 * HOUR <= year_start(y); m = HistGradientBoostingRegressor(learning_rate=.04, max_iter=150, max_leaf_nodes=8, min_samples_leaf=400, l2_regularization=100, max_features=.3, early_stopping=False, random_state=1).fit(X[k], v[k]); M[y] = m
        for d, p in zip(D, P["trees"]): j = inyear(d, y); p[j] = m.predict(d["X"][j]) if j.any() else p[j]
        print(y, "trained on", int(k.sum()), flush=True)
    P["trees, uptrend only"] = [np.where(d["T"] == 1, p, np.nan) for d, p in zip(D, P["trees"])]
    P["fall 4h, any trend"] = [-d["X"][:, ix("mv_4h")].astype(float) for d in D]; plain = [np.where(d["T"] == 1, -d["X"][:, ix("mv_4h")], np.nan).astype(float) for d in D]
    for K in (1.0, .8):
        ref = pd.concat([take([np.where(inyear(d, y), p, np.nan) for d, p in zip(D, plain)], lambda d: K) for y in range(2020, 2025)]); cnt = pd.to_datetime(ref.t, unit="ms").dt.year.value_counts()
        print(f"\nplain fast fall at {K}:", text("", ref))
        for nm, p in P.items():
            out = []
            for y in range(2020, 2025):
                q = [np.where(inyear(d, y), z, np.nan) for d, z in zip(D, p)]; a, b = np.nanmin(np.concatenate(q)), np.nanmax(np.concatenate(q))
                for _ in range(22):
                    m = (a + b) / 2; n = len(take(q, lambda d: m)) if any(np.nansum(z >= m) for z in q) else 0
                    if n > cnt[y]: a = m
                    else: b = m
                out.append(take(q, lambda d: b))
            tr = pd.concat(out, ignore_index=True); lab.trial("mlscalp", f"5m fall-only {nm}, as many as plain {K}", tr, dict(hold=4, stop=1.5, matched_to=K), quiet=True); z = lab.diff(tr, ref)
            print(text(f"  {nm}", tr), f"| vs plain {z['diff']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}]", f"| in uptrend {100 * (tr['T'] == 1).mean():.0f}%", flush=True)
    # which readings does it lean on? shuffle inside the fall candles, look at the best 5% of each year
    rng = np.random.default_rng(1); Xa, va, ta = cat("X", 3), cat("net", 3), cat("t", 3); yr = pd.to_datetime(ta, unit="ms").year.to_numpy()
    def best(j=None):
        o = []
        for y in range(2020, 2025):
            k = yr == y; Z = Xa[k]
            if j is not None: Z = Z.copy(); Z[:, j] = Z[rng.permutation(len(Z)), j]
            p = M[y].predict(Z); o.append(va[k][p >= np.quantile(p, .95)].mean())
        return np.mean(o)
    r0 = best(); L = sorted([(r0 - np.mean([best(j) for _ in range(2)]), n) for j, n in enumerate(names)], reverse=True)
    print(f"\nbest 5% of fall candles earns {r0:+.3f}; lost when shuffled:", " ".join(f"{n} {a:+.3f}" for a, n in L[:14]))
