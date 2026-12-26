"""Shorts study, part 2: the entries stay, only the way out of a short changes. Discovery data, 1h.

    python shorts_exits.py

Every plan is run on all four rules. A plan is only interesting if it helps most of them, not one. Printed per rule: net R per
trade and the difference to the rule's normal exits (weeks resampled for both together), then R per year and coin.
"""
from shorts_core import *

FALL = lambda k: (lambda R: np.nan_to_num(R["fall4"]) >= k)
PLANS = {
    "cover after a 4h fall of 0.8 daily ATR": dict(cover=FALL(0.8)),
    "cover after a 4h fall of 1.25 daily ATR": dict(cover=FALL(1.25)),
    "half off at 1.5R": dict(tp1R=1.5, f1=.5),
    "half off at 3R": dict(tp1R=3.0, f1=.5),
    "everything off at 3R": dict(tp2R=3.0),
    "trail 3 ATR(1h)": dict(trailR=0, trail_atr=3.0),
    "trail 5 ATR(1h)": dict(trailR=0, trail_atr=5.0),
    "trail 1.5 daily ATR": dict(trailR=0, trail_atr=1.5, unit="DA"),
    "out after 1 day": dict(max_bars=24),
    "out after 3 days": dict(max_bars=72),
}


def table(B, side, plans, quiet=True, base=None):
    """All plans on all four rules; returns the trades. base: trades to compare with (default: the rule's normal exits)."""
    T = {}
    for n in RULES:
        sig = B.signals(n, side); T[n, "base"] = B.run(sig, n, side)
        for p, kw in plans.items():
            T[n, p] = B.run(sig, n, side, **kw)
            lab.trial(FAMILY, f"{side} {n}: {p}", T[n, p], dict(rule=n, side=side, plan=p), quiet=True)
    ry = lambda t: closed(t).net.sum() / closed(t).groupby("sym").t.agg(lambda x: (x.max() - x.min()) / (365.25 * 86_400_000)).sum()
    print(f"\n{side.upper()}S: net R per trade (difference to normal exits, chance it is better) R per year and coin")
    for p in ["base"] + list(plans):
        o, ds = [], []
        for n in RULES:
            a, z = closed(T[n, p]), closed(T[n, "base"])
            q = lab.diff(a, z) if p != "base" else dict(diff=0, p_better=.5); ds.append(q["diff"])
            o.append(f"{n[:9]:9s}{a.net.mean():+.2f} ({q['diff']:+.2f} {q['p_better']:.2f}) {ry(T[n, p]):+5.1f}/y")
        print(f"{p:40s} " + " | ".join(o) + f" | mean diff {np.mean(ds):+.3f}", flush=True)
    return T


if __name__ == "__main__":
    B = Bench()
    T = table(B, "short", PLANS)
    print("\nby year, all four rules pooled"); K = ["base"] + list(PLANS)
    for p in K:
        t = pd.concat([closed(T[n, p]).assign(rule=n) for n in RULES]); y = pd.to_datetime(t.t, unit="ms").dt.year
        print(f"  {p:40s} " + " ".join(f"{k}: {v:+.2f}" for k, v in t.groupby(y).net.mean().items()) +
              f"   20-22 {t[t.t < CUT].net.mean():+.3f}  23-24 {t[t.t >= CUT].net.mean():+.3f}   win {100 * (t.net > 0).mean():.0f}%")
