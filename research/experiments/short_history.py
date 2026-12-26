"""A free TradingView plan loads 5,000 candles: 17 days on a 5-minute chart, 52 on 15 minutes, 208 on 1 hour. The script's trades start at the first loaded
candle, so older ones are unknown to it. How often does the main dashboard then show another trade than with the full history?
Hourly candles, main 2.3, one look every 25 hours; trends and ranges have their full history in every case.      python -m experiments.short_history"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V


def job(sym):
    b = lab.bars(sym, "1h"); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"]); v = V.VERSIONS["v2.3"]; r = V.readings(ch, b["step"]); s = V.signals(v, r); n = len(b["c"]); sig = np.flatnonzero(s["dir"] != 0); memo = {}

    def trade(i):
        """Index at which the trade signalled at candle i is over (0 = price opened beyond the stop)."""
        if i not in memo:
            d, e = int(s["dir"][i]), b["o"][min(i + 1, n - 1)]; j = 0
            if (e - s["stop"][i]) * d > 0:
                p = V.Position(v.setups[0], d, b["c"][i], s["stop"][i], e, int(b["t"][min(i + 1, n - 1)]), b["step"]); j = i + 1
                while j < n and not p.why: p.on_candle(int(b["t"][j]), b["o"][j], b["h"][j], b["l"][j], b["c"][j], r["a1"][j], s["cover"][j]); j += 1
            memo[i] = j - 1
        return memo[i]

    def state(now, start):
        """Signal candle of the trade that is open at the close of candle `now` when the chart begins at `start`; -1 = none."""
        k = np.searchsorted(sig, start)
        while k < len(sig) and sig[k] <= now:
            i = sig[k]; z = trade(i)
            if z < 0: k += 1; continue
            if z > now: return i
            k = max(k + 1, np.searchsorted(sig, z))
        return -1
    out = []
    for now in range(max(lab.WARMUP["1h"], int(np.searchsorted(b["t"], lab.START))) + 5000, n - 1, 25):
        full = state(now, lab.WARMUP["1h"]); out.append((full,) + tuple(state(now, now - 24 * d) for d in (17, 52, 208)) + (now,))
    return pd.DataFrame(out, columns=["full", "d17", "d52", "d208", "now"]).assign(sym=sym)


if __name__ == "__main__":
    d = pd.concat(lab.pmap(job, lab.MAJORS, 5)); has = d[d.full >= 0]; print(len(d), "looks,", f"{100 * len(has) / len(d):.0f}% with an open trade")
    for c, nm in (("d17", "5m chart, 17 days"), ("d52", "15m chart, 52 days"), ("d208", "1h chart, 208 days")):
        print(f"{nm:20s} open trade forgotten {100 * (has[c] < 0).mean():4.1f}%   another trade shown {100 * ((has[c] >= 0) & (has[c] != has.full)).mean():4.1f}%   trade shown where there is none {100 * (d[d.full < 0][c] >= 0).mean():4.1f}%")
    t = pd.concat([V.backtest(V.VERSIONS["v2.3"], (lambda b: {k: b[k] for k in "tohlc"} | dict(step=b["step"]))(lab.bars(s, "1h")), first=lab.WARMUP["1h"]) for s in lab.MAJORS]); w = t["size"] * t.net; long_ = t.hold_h > 17 * 24
    print(f"trades longer than 17 days: {long_.sum()} of {len(t)}, they made {100 * w[long_].sum() / w.sum():.0f}% of the whole profit")
