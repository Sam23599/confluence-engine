"""What the same exits earn without any skill.   python experiments/ceiling_yardstick.py 1h|15m

Random direction, always long, always short, and the plain 5-day breakout with the 4-hour trend, all with a 3 ATR stop
and a 5 ATR trail, one position per coin.
"""
import sys
from ceiling_trades import *

if __name__ == "__main__":
    tf = sys.argv[1]; out = {k: [] for k in ("random", "long", "short", "breakout")}
    for s in lab.MAJORS:
        b = lab.bars(s, tf); f = feats.load(s, tf, columns=["atr", "tr_4h"]); a, c = f.atr.to_numpy(float), b["c"]
        lo = max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START)))
        rng = np.random.default_rng(len(s) + lab.MAJORS.index(s))
        i = np.arange(lo, len(c) - 2)
        ev = lambda i, d: pd.DataFrame(dict(i=i, dir=d, sl=c[i] - d * 3 * a[i]))
        out["random"].append(lab.simulate(b, ev(i, rng.choice([1, -1], len(i))), TRAIL))
        out["long"].append(lab.simulate(b, ev(i, np.ones(len(i), int)), TRAIL))
        out["short"].append(lab.simulate(b, ev(i, -np.ones(len(i), int)), TRAIL))
        n = 5 * 24 * HOUR // lab.STEP[tf]
        hh, ll = lab.shift(lab.highest(b["h"], n), 1), lab.shift(lab.lowest(b["l"], n), 1)
        u = (c > hh) & (f.tr_4h.to_numpy() > .9); w = (c < ll) & (f.tr_4h.to_numpy() < -.9)
        j = i[(u | w)[i]]
        out["breakout"].append(lab.simulate(b, ev(j, np.where(u[j], 1, -1)), TRAIL))
    for k, v in out.items():
        tr = lab.one_at_a_time(pd.concat(v))
        r = lab.trial("ceiling", f"{tf} yardstick {k}", tr, dict(tf=tf, kind=k, stop=3, trail=5))
        print("      ", sides(tr), r["by_year"], flush=True)
