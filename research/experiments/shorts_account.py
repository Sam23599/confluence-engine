"""Shorts study, part 8: what shorts do to an account that already trades the longs. Discovery data, 1h.

    python shorts_account.py

Ten coins, each trade risks 1 R (shorts also at half size). A week's result is the sum of the trades closed in it. Shown for
every rule: yearly results in R for the whole account, average yearly gain, deepest fall from a peak, weekly Sharpe ratio, and
the size of shorts (in units of the long size) that would have given the best Sharpe. Blocks of 4 weeks are resampled to see
how sure the change in Sharpe is.
Shorts: "normal" = as in the rule; "cover" = also out after a 4-hour fall of 1.25 daily ATR; "cover, not up" = the same, and only
taken when the coin's own daily trend is not up.
"""
from shorts_core import *
from shorts_exits import FALL

NOTUP = lambda R: np.isfinite(R["d"]) & (R["d"] < 1)
KIND = {"normal": (None, {}), "cover": (None, dict(cover=FALL(1.25))), "cover, not up": (NOTUP, dict(cover=FALL(1.25)))}
W0, NW = T0 // lab.WEEK, T1 // lab.WEEK - T0 // lab.WEEK + 1


def weekly(B, t):
    t = closed(t); xt = np.concatenate([B.B[s]["t"][np.minimum(g.exit_i.to_numpy(), len(B.B[s]["t"]) - 1)] for s, g in t.groupby("sym", sort=False)])
    r = np.concatenate([g.net.to_numpy() for _, g in t.groupby("sym", sort=False)])
    return np.bincount((xt // lab.WEEK - W0).astype(int), r, NW)[:NW]


sharpe = lambda x: x.mean(-1) / x.std(-1) * np.sqrt(52)
fall = lambda x: float((np.maximum.accumulate(np.r_[0, np.cumsum(x)]) - np.r_[0, np.cumsum(x)]).max())
YR = pd.to_datetime((np.arange(NW) + W0) * lab.WEEK, unit="ms").year.to_numpy()


def best_weight(l, s):
    C_ = np.cov(l, s); m = np.array([l.mean(), s.mean()]); w = np.linalg.solve(C_, m); return w[1] / w[0]


def boot(l, s, w, n=4000, k=4, seed=11):
    """share of resampled histories in which adding w x shorts gives a better Sharpe ratio, and the 90% range of the change"""
    g = np.random.default_rng(seed).integers(0, NW - k + 1, (n, NW // k)); i = (g[:, :, None] + np.arange(k)).reshape(n, -1)
    d = sharpe(l[i] + w * s[i]) - sharpe(l[i]); return (d > 0).mean(), np.percentile(d, 5), np.percentile(d, 95)


def row(nm, x):
    y = [x[YR == v].sum() for v in range(2020, 2025)]
    print(f"  {nm:34s} " + " ".join(f"{v:+7.0f}" for v in y) + f" | {np.mean(y):+6.0f}/y | deepest fall {fall(x):5.0f}R = {fall(x) / max(np.mean(y), 1e-9):4.1f} years of gains | Sharpe {sharpe(x):.2f} "
          f"(20-22 {sharpe(x[YR <= 2022]):.2f}, 23-24 {sharpe(x[YR >= 2023]):.2f})", flush=True)


if __name__ == "__main__":
    B = Bench(); tot = {}
    for n in RULES:
        l = weekly(B, B.run(B.signals(n, "long"), n, "long")); tot.setdefault("long", []).append(l)
        print(f"\n{n}\n  {'R of the account, all ten coins':34s} " + " ".join(f"{y:7d}" for y in range(2020, 2025))); row("longs only", l)
        for k, (f, x) in KIND.items():
            t = B.run(B.signals(n, "short", f), n, "short", **x)
            if k == "cover, not up": show(f"short {n}, cover 1.25, daily not up", t, dict(rule=n, cover=1.25, only_if="own daily not up"), quiet=True)
            s = weekly(B, t); tot.setdefault(k, []).append(s)
            row(f"shorts alone ({k})", s)
            for w in (.5, 1.0):
                p, lo, hi = boot(l, s, w); row(f"longs + {w:.1f} x shorts ({k})", l + w * s); print(f"      Sharpe better in {100 * p:.0f}% of resamples, change {lo:+.2f} to {hi:+.2f}")
            print(f"      correlation with longs {np.corrcoef(l, s)[0, 1]:+.2f}, best size of shorts {best_weight(l, s):.2f} (20-22 {best_weight(l[YR <= 2022], s[YR <= 2022]):.2f}, 23-24 {best_weight(l[YR >= 2023], s[YR >= 2023]):.2f})")
    print("\nall four rules together"); L = np.sum(tot["long"], 0); row("longs only", L)
    for k in KIND:
        S = np.sum(tot[k], 0); row(f"shorts alone ({k})", S)
        for w in (.5, 1.0):
            p, lo, hi = boot(L, S, w); row(f"longs + {w:.1f} x shorts ({k})", L + w * S); print(f"      Sharpe better in {100 * p:.0f}% of resamples, change {lo:+.2f} to {hi:+.2f}")
        print(f"      correlation {np.corrcoef(L, S)[0, 1]:+.2f}, best size {best_weight(L, S):.2f} (20-22 {best_weight(L[YR <= 2022], S[YR <= 2022]):.2f}, 23-24 {best_weight(L[YR >= 2023], S[YR >= 2023]):.2f})")
