"""Main edition, step 3: what is the trend score good for? As a filter on the breakout and pullback entries, as a direction switch,
or as the exit (leave when it reaches the opposite level) instead of, or together with, the trail.

    python experiments/combine_score_roles.py
"""
from combine_core import *
from combine_unions import by_module, versus


def switch(K, d, x=30):
    """True while the last extreme of the score (+x or -x) was on the side of d."""
    if "state" not in K: K["state"] = pd.Series(np.where(K["S"] >= x, 1.0, np.where(K["S"] <= -x, -1.0, np.nan))).ffill().fillna(0).to_numpy()
    return K["state"] == d


def early(T):
    f = ok(T); f = f[f.why == "FLIP"]; return f"score exits {len(f) / len(ok(T)):.0%} of trades, {100 * (f.hold_h <= 3).mean() if len(f) else 0:.0f}% of them within two candles; pullbacks: {len(f[f['mod'] == 0]) / max((ok(T)['mod'] == 0).sum(), 1):.0%} left by score"


if __name__ == "__main__":
    BD, SD = ["BO20", "DEEP"], ["DEEP", "SCORE"]
    print("as an entry condition, breakout + pullback, stop 3 trail 8")
    for x in (0, 15, 30):
        r = run(BD, gate=lambda K, d: K["S"] * d >= x); show(f"BO20+DEEP 3/8 score>={x}", *r, dict(modules=BD, stop=3, trail=8, score_min=x)); print("      ", by_module(r[0]))
    r = run(BD, gate=switch); show("BO20+DEEP 3/8 score switch 30", *r, dict(modules=BD, stop=3, trail=8, switch=30)); print("      ", by_module(r[0]))
    print("\nas the exit")
    for nm, m in (("BO20+DEEP", BD), ("SCORE", ["SCORE"]), ("DEEP+SCORE", SD)):
        for p in (dict(stop=3, trail=0, leave=0), dict(stop=3, trail=0, leave=30), dict(stop=3, trail=0, leave=50), dict(stop=3, trail=8, leave=30),
                  dict(stop=5, trail=0, leave=30), dict(stop=5, trail=0, leave=50), dict(stop=5, trail=8)):
            if nm == "SCORE" and p in (dict(stop=5, trail=0, leave=30), dict(stop=3, trail=0, leave=50)): continue
            if nm == "DEEP+SCORE" and p["leave"] != 30 if "leave" in p else nm == "DEEP+SCORE": continue
            lab_ = f"{nm} stop {p['stop']}" + (f" trail {p['trail']}" if p["trail"] else "") + (f" leave -{p['leave']}" if "leave" in p else "")
            r = run(m, **p); show(lab_, *r, dict(modules=m, **p)); print("      ", by_module(r[0]), "|", early(r[0]))
    print("\nyardsticks for the score exit, stop 5: random entries with the 4h trend")
    for nm, m, p in (("BO20+DEEP", BD, dict(stop=5, trail=0, leave=30)), ("SCORE", ["SCORE"], dict(stop=5, trail=0, leave=30)), ("BO20+DEEP", BD, dict(stop=3, trail=0, leave=30))):
        r = run(m, **p); print(f"  {nm} {p}:", versus(*r[:2], **p))
