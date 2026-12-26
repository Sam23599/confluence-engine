"""Main edition, step 4: a second signal while a trade is open. Same direction: ignore it, move the stop up to where the new signal
would put it, or add one more unit (own stop, same exit). Opposite direction: ignore, close, reverse, or tighten the stop.

    python experiments/combine_second_signal.py
"""
from combine_core import *
from combine_unions import by_module

BD = ["BO20", "DEEP"]
PLANS = {"trail 8": dict(stop=3, trail=8), "score exit": dict(stop=3, trail=0, leave=30)}
WAYS = {"trail 8": [dict(same="reanchor"), dict(same="add", add_at=0.0), dict(same="add", add_at=1.0), dict(opp="close"), dict(opp="reverse"), dict(opp="tighten", tight=3.0)],
        "score exit": [dict(same="reanchor"), dict(same="add", add_at=0.0), dict(same="add", add_at=1.0), dict(opp="reverse")]}


def block_boot(Ea, Eb, width=8, n=4000, seed=3):
    """Difference of two rules in R per year per coin, weekly Sharpe and R per year / fall-free risk, resampling blocks of `width` weeks for both together."""
    A, B = weekly(Ea).sum(0), weekly(Eb).sum(0); k = len(A) // width; A, B = A[:k * width].reshape(k, width), B[:k * width].reshape(k, width)
    ix = np.random.default_rng(seed).integers(0, k, (n, k)); a, b = A[ix].reshape(n, -1), B[ix].reshape(n, -1)
    sh = lambda x: x.mean(1) / x.std(1) * np.sqrt(52); y = lambda x: x.mean(1) * 52.18 * 5 / coin_years()
    out = []
    for nm, d, p in (("R/y", y(a) - y(b), y(A.reshape(1, -1)) - y(B.reshape(1, -1))), ("Sharpe", sh(a) - sh(b), sh(A.reshape(1, -1)) - sh(B.reshape(1, -1)))):
        out.append(f"{nm} {p[0]:+.2f} [{np.percentile(d, 5):+.2f},{np.percentile(d, 95):+.2f}] better in {100 * (d > 0).mean():.0f}%")
    return "  ".join(out)


if __name__ == "__main__":
    base = {}
    for pn, p in PLANS.items():
        base[pn] = run(BD, **p); print(f"\n{pn}: base (counted before)"); show("  ignore everything", *base[pn], log=False)
        for w in WAYS[pn]:
            r = run(BD, **p, **w); nm = " ".join(f"{k} {v}" for k, v in w.items())
            show(f"BO20+DEEP {pn}, {nm}", *r, dict(modules=BD, **p, **w)); o = ok(r[0])
            x = o[o.leg == 1]; ex = f"added units n={len(x)} net {x.net.mean():+.3f} win {100 * (x.net > 0).mean():.0f}% | " if len(x) else ""
            print(f"       {ex}against ignoring: {block_boot(r[1], base[pn][1])}")
    print("\nscore exit against trail 8, same entries and stop:", block_boot(base["score exit"][1], base["trail 8"][1]), lab.diff(base["score exit"][0], base["trail 8"][0]))
    for d, nm in ((1, "long"), (-1, "short")):
        f = lambda t: t[t.dir == d]; print("  ", nm, lab.diff(f(base["score exit"][0]), f(base["trail 8"][0])))
