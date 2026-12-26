"""Fair test of timing: slide the whole signal history of a rule in time and trade it again.

    python experiments/ceiling_shift.py

The slide is the same for all coins and wraps around inside 2020-2024 (60 days to 4.8 years). Clustering, the mix of
longs and shorts, the one-position rule, the exits and the rise of the market all stay; only the timing is destroyed.
Reported: the average of the shifted versions (what the rule earns without timing) and how often they beat the real one.
"""
from ceiling_skill import *
from ceiling_ic import load

T0, T1 = lab.START, int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)


def prepared(tf, src):
    return {s: atr_on(s, tf, src) for s in lab.MAJORS}


def fast(ent, D, stop=3.0, x=TRAIL):
    """mean net R of all, longs, shorts, and the number of trades; one position per coin"""
    tot = []
    for s, (ct, side) in ent.items():
        b, a = D[s]; i = np.searchsorted(b["t"] + b["step"], ct); k = i < len(b["t"]) - 2; i, w = i[k], side[k]
        o = np.argsort(i, kind="stable"); i, w = i[o], w[o]; k = np.isfinite(a[i]); i, w = i[k], w[k]
        r = lab.simulate(b, pd.DataFrame(dict(i=i, dir=w, sl=b["c"][i] - w * stop * a[i])), x, a)
        ex, fi, net, end = r.exit_i.to_numpy(), r.fill_i.to_numpy(), r.net.to_numpy(), (r.why == "END").to_numpy(); free = -1
        for q in range(len(i)):
            if i[q] >= free:
                free = ex[q]
                if fi[q] >= 0 and not end[q]:
                    tot.append((net[q], w[q]))
    v = np.array(tot); return v[:, 0].mean(), v[v[:, 1] > 0, 0].mean(), v[v[:, 1] < 0, 0].mean(), len(v)


def shift_test(name, ent, D, n=200, seed=8):
    real = fast(ent, D); span = T1 - T0; rng = np.random.default_rng(seed); out = []
    first = {s: max(T0, int(D[s][0]["t"][0]) + 1008 * HOUR) for s in ent}
    for off in rng.integers(60 * 24, span // HOUR - 60 * 24, n) * HOUR:
        e = {}
        for s, (ct, w) in ent.items():
            q = T0 + (ct - T0 + off) % span; k = q >= first[s]; e[s] = (q[k], w[k])
        out.append(fast(e, D))
    o = np.array(out)
    print(f"{name:52s} real {real[0]:+.3f} (long {real[1]:+.3f} short {real[2]:+.3f}, n {real[3]}) | shifted {o[:, 0].mean():+.3f} (long {o[:, 1].mean():+.3f} "
          f"short {o[:, 2].mean():+.3f}) sd {o[:, 0].std():.3f} | skill {real[0] - o[:, 0].mean():+.3f} = {(real[0] - o[:, 0].mean()) / o[:, 0].std():+.1f} sd, "
          f"beaten by {100 * (o[:, 0] >= real[0]).mean():.1f}% | long skill {real[1] - o[:, 1].mean():+.3f} ({100 * (o[:, 1] >= real[1]).mean():.0f}%) short skill {real[2] - o[:, 2].mean():+.3f} ({100 * (o[:, 2] >= real[2]).mean():.0f}%)", flush=True)


if __name__ == "__main__":
    Z = load("1h"); E = {}
    for col in ("trees_4h", "trees_1d", "trees_3d", "ridge_3d"):
        thr = thresholds(Z, col, .90); E[f"model {col} top 10%"] = {s: model_entries(s, "1h", col, thr) for s in lab.MAJORS}
    for nm, f in {"5d breakout, 4h trend": BREAKOUT["5d breakout with 4h trend"], "20d breakout": BREAKOUT["20d breakout"],
                  "5d breakout, coin+btc 4h trend": SIMPLE["coin+btc 4h trend, 5d breakout"],
                  "state coin+btc 4h trend, btc 1d < 0": SIMPLE["coin+btc 4h trend, btc 1d move < 0"],
                  "state 4 trends, btc 1d < 0": SIMPLE["+ btc 1d move < 0"], "state 7d and 30d momentum > 0.5": SLOW["7d and 30d momentum > 0.5"]}.items():
        E[nm] = {s: rule_entries(s, "1h", f) for s in lab.MAJORS}
    for src in ("1h", "4h"):
        D = prepared("1h", src); print(f"--- 1h chart, exits sized by the {src} ATR")
        for nm, e in E.items():
            shift_test(nm, e, D)
