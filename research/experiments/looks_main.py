"""Main 2.3 for somebody who looks at the chart a few times a day and does nothing in between.

At each look, five minutes after it starts:
- a trade that began since then and is not older than `age` hours is joined at the price of that moment, with the planned position size and the stop the
  dashboard shows (the state after the last closed hour);
- the stop order of an open trade is moved to that level;
- a trade the script has left in the meantime is closed at the market.
Between the looks only the resting stop order works, checked on 5-minute candles. Results are per signal of the script in units of the planned risk;
a signal that is missed counts as zero. Times are Indian Standard Time.      python -m experiments.looks_main [parts ...]"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V, scoreboard
from evaluate import PARTS

H, M5, DAY, IST = 3_600_000, 300_000, 86_400_000, 19_800_000
PLANS = {"always there": None, "5 looks 08 11:30 15 19 23": (8, 11.5, 15, 19, 23), "4 looks 08 13 18 23": (8, 13, 18, 23), "3 looks 08 14 21": (8, 14, 21), "2 looks 08 20": (8, 20), "1 look 21": (21,)}
AGES = (6, 10, 12, 24)


def job(j):
    sym, part, cost = j; where, _, lo, hi = PARTS[part]; b, f = lab.bars(sym, "1h", where), lab.bars(sym, "5m", where); ch = {k: b[k] for k in "tohlc"} | dict(step=H); v = V.VERSIONS["v2.3"]; r = V.readings(ch, H); s = V.signals(v, r)
    T, ft = b["t"], f["t"]; base = V.backtest(v, ch, first=max(lab.WARMUP["1h"], int(np.searchsorted(T, lo)))); base = base[base.t < hi]; out = []
    for q in base.itertuples():
        p = V.Position(v.setups[0], q.dir, q.ref, q.stop, q.entry, q.t_in, H); k = q.i + 1; when, stops = [int(T[q.i]) + H], [q.stop]       # stop known after each closed hour
        while k < len(T) and not p.why:
            p.on_candle(int(T[k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k], s["cover"][k]); k += 1
            if p.leave or p.why: break
            when.append(int(T[k - 1]) + H); stops.append(p.stop)
        over = int(T[min(k, len(T)) - 1]) + H; when, stops, d = np.array(when), np.array(stops), q.dir                                       # from here on the dashboard says the trade is over
        for plan, hours in PLANS.items():
            for age in AGES:
                if hours is None: out.append((plan, age, True, q.net + (V.COST - cost) * q.entry / abs(q.ref - q.stop), q.size, q.t, d)); continue
                day0 = (when[0] + IST) // DAY; looks = np.array([(day0 + n) * DAY - IST + h * H for n in range(0, 400) for h in hours]); looks = looks[looks >= when[0]]; e = stop = None; net = 0.0
                for x in looks:
                    now = int(np.searchsorted(ft, x + M5))
                    if now >= len(ft): e = None; break                                                                                       # data ends: leave the trade out
                    if e is not None:
                        lows = (f["l"][last:now] <= stop) if d == 1 else (f["h"][last:now] >= stop)
                        if lows.any():
                            z = last + int(np.argmax(lows)); o = f["o"][z]; px = o if (o - stop) * d < 0 and z > last else stop; net = ((px - e) * d - cost * e) / p.risk; break
                    if x >= over:                                                                                                            # the script is out
                        if e is not None: net = ((f["o"][now] - e) * d - cost * e) / p.risk
                        break
                    level = stops[np.searchsorted(when, x, side="right") - 1]
                    if e is None:
                        if x - when[0] > age * H: break
                        if (f["o"][now] - level) * d <= 0: break
                        e, stop, last = f["o"][now], level, now
                    else:
                        if (level - stop) * d > 0: stop = level
                        if (f["o"][now] - stop) * d <= 0: net = ((f["o"][now] - e) * d - cost * e) / p.risk; break
                        last = now
                out.append((plan, age, e is not None, net, q.size, q.t, d))
    return pd.DataFrame(out, columns=["plan", "age", "joined", "net", "w", "t", "dir"]).assign(sym=sym)


if __name__ == "__main__":
    cost = next((float(a[6:]) / 100 for a in sys.argv[1:] if a.startswith("cost=")), V.COST); parts = [a for a in sys.argv[1:] if not a.startswith("cost=")] or ["discovery", "valid-time", "valid-coins", "old-years"]
    for part in parts:
        d = pd.concat(lab.pmap(job, [(s, part, cost) for s in PARTS[part][1]], 5), ignore_index=True); d["r"] = d.w * d.net; print(f"== {part}, cost {100 * cost:.2f}%   average per signal (signals joined)")
        for plan in PLANS:
            g = d[d.plan == plan].groupby("age"); a = g.r.sum() / g.w.sum(); n = g.joined.mean()
            print(f"  {plan:28s}" + "   ".join(f"up to {h:2d} h: {a[h]:+.3f} R ({100 * n[h]:3.0f}%)" for h in (AGES if PLANS[plan] else AGES[:1])), flush=True)
            for h in (AGES if PLANS[plan] else AGES[:1]): x = d[(d.plan == plan) & (d.age == h)]; lab.trial("looks", f"{part} {plan} age {h}", x.assign(filled=x.joined, why="x", tf="1h", gross=x.net, hold_h=0.0), dict(plan=plan, age=h), where=part, quiet=True)
