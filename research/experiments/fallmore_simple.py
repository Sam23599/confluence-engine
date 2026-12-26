"""The simplest version that keeps the gain: round-one rule with the looser trend filter (last daily close above its EMA200) and the plain
4-hour exit, no target. Same detail and yardsticks as the final plans. Also counts the 15m run of the old filter with the new target."""
from fallmore_final import *

if __name__ == "__main__":
    fam = "fallmore-yardstick"; P = dict(share=0)
    for tf in ("5m", "15m"):
        tr, s = go("plan S, time exit only", tf, **P); detail(tr, s)
        y, sy = go("plan S random buys", tf, fam, show=False, mode="random", **P); g = lab.diff(tr, y); print(f"      random buys, same market and exits: win {sy['win']:.1f} net {sy['net']:+.3f} -> gap {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]")
        z = pd.concat([go(f"plan S slid {q}d", tf, fam, show=False, mode="slid", days=q, **P)[0] for q in (-5, -3, -2, 2, 3, 5)]); g = lab.diff(tr, z)
        print(f"      signals slid by 2, 3, 5 days both ways: win {100 * (done(z).net > 0).mean():.1f} net {done(z).net.mean():+.3f} -> gap {g['diff']:+.3f} [{g['lo']:+.3f},{g['hi']:+.3f}]", flush=True)
    run("e", [dict(name="15m old filter, target at half the fall", q="sig & T==1 & f4>=1", tf="15m", share=.5)])
