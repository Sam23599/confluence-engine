"""Adding to winners in main 2.3: a second (and third) position when a 20-day breakout signal appears in the direction of the open trade and price
has moved at least 5 or 8 one-hour ATRs since the last entry. Each addition has its own first stop (3 ATR) and trail (8 ATR).
Decided before the first run (26 December 2026, 07:31): worth a note only if the additions earn at least as much per trade as first entries.
    python -m experiments.add_main"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V


def job(sym):
    v = V.VERSIONS["v2.3"]; b = lab.bars(sym, "1h"); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"]); r = V.readings(ch, b["step"]); s = V.signals(v, r)
    base = V.backtest(v, ch, first=lab.WARMUP["1h"]); base = base[base.t >= lab.START]; sig = np.flatnonzero(s["dir"] != 0); out = []
    for gap in (5, 8):
        for k in base.itertuples():
            last, n = k.entry, 0; end = int(np.searchsorted(b["t"], k.t_out))
            for i in sig[(sig > k.i) & (sig < end)]:
                if n == 2: break
                if s["dir"][i] != k.dir or (b["c"][i] - last) * k.dir < gap * r["a1"][i] or i + 1 >= len(b["c"]): continue
                e = b["o"][i + 1]; stop = s["stop"][i]
                if (e - stop) * k.dir <= 0: continue
                p = V.Position(v.setups[0], k.dir, b["c"][i], stop, e, int(b["t"][i + 1]), b["step"]); j = i + 1
                while j < len(b["c"]) and not p.why: p.on_candle(int(b["t"][j]), b["o"][j], b["h"][j], b["l"][j], b["c"][j], r["a1"][j], s["cover"][j]); j += 1
                if not p.why: break
                n += 1; last = e; out.append(dict(gap=gap, nr=n, t=int(b["t"][i]), dir=k.dir, net=p.net, gross=p.gross, why=p.why, hold_h=(p.t_out - p.t_in) / V.HOUR, base=k.net))
    return base.assign(sym=sym, tf="1h", filled=True), pd.DataFrame(out).assign(sym=sym, tf="1h", filled=True)


if __name__ == "__main__":
    r = lab.pmap(job, lab.MAJORS, 5); base, add = pd.concat([x[0] for x in r]), pd.concat([x[1] for x in r])
    lab.trial("add main", "first entries", base)
    for gap in (5, 8):
        for n in (1, 2): lab.trial("add main", f"addition {n}, after {gap} ATR", add[(add.gap == gap) & (add.nr == n)], dict(gap=gap, n=n))
        for d, nm in ((1, "longs"), (-1, "shorts")): lab.trial("add main", f"additions after {gap} ATR, {nm}", add[(add.gap == gap) & (add.dir == d)], dict(gap=gap, side=nm))
        q = lab.diff(add[add.gap == gap], base); print("   against first entries", q)
