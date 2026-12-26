"""Is the new version better than the round-one rule? Compares yearly R per coin on the same weeks (whole weeks resampled together).
The variants are counted in the registry by the other scripts
(the two 15m half-steps, old filter with new target and new filter with old exit, by fallmore_simple.py)."""
import json
from fallmore_final import *


def per_week(tr):
    t = done(tr); w = t.groupby(t.t // lab.WEEK).net.sum(); return w


def versus_total(a, b, yrs, boot=4000):
    x = pd.concat([per_week(a), per_week(b)], axis=1).fillna(0.).to_numpy(); d = x[:, 0] - x[:, 1]; n = len(d)
    r = np.random.default_rng(3).multinomial(n, np.full(n, 1 / n), boot) @ d / yrs
    return f"{d.sum() / yrs:+.1f} R a year per coin [{np.percentile(r, 5):+.1f},{np.percentile(r, 95):+.1f}], better in {100 * (r > 0).mean():.0f}% of resamples"


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        y = years(tf); old = collect([dict(name="old", q="sig & T==1 & f4>=1", tf=tf), dict(name="old filter, new target", q="sig & T==1 & f4>=1", tf=tf, share=.5), dict(name="new filter, old exit", q="sig & a200==1 & f4>=1", tf=tf)])
        a, b = ev_trades(fall_buy, tf, "discovery", workers=2, share=.5), b_trades(tf); d = ev_trades(fall_buy, tf, "discovery", workers=2, share=.5, k=1.5); c = pd.concat([a, d])
        for nm, p, q in (("plan A - round-one rule", a, old["old"]), ("new filter alone", old["new filter, old exit"], old["old"]), ("new target alone", old["old filter, new target"], old["old"]), ("plan B - plan A", b, a), ("plan B - round-one rule", b, old["old"]), ("plan C - plan A", c, a)):
            print(f"{tf:3s} {nm:26s} {versus_total(p, q, y)} | per trade {lab.diff(p, q)}")
    r = [json.loads(x) for x in open(lab.REGISTRY)]; f = [x["name"] for x in r if x["family"] == "fallmore"]
    print("fallmore tries in the registry:", len(f), "distinct:", len(set(f)))
