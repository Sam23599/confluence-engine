"""Main 2.3 and scalp 1.5 year by year on the eight default coins, in % of the account at the README's risk (0.1% and 0.2% per trade): sum of all trades and
deepest fall within the year, open trades valued every hour.      python -m experiments.years      (2026 needs open_lockbox.py)"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V, scoreboard
from evaluate import PARTS, MS

EIGHT = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]; WHERE = "all" if os.path.isdir(os.path.join(lab.ROOT, "all")) and os.access(os.path.join(lab.ROOT, "all"), os.R_OK) else "open"; H = 3_600_000


def job(j):
    name, sym = j; v = V.VERSIONS[name]; b = lab.bars(sym, v.chart, WHERE); t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=lab.WARMUP[v.chart], keep_open=True); T, C = b["t"], b["c"]; out = []
    for q in t.itertuples():
        a, z = np.searchsorted(T, q.t_in), np.searchsorted(T, q.t_out); inc = np.diff(np.r_[0.0, (C[a:z] - q.entry) * q.dir / abs(q.ref - q.stop), q.gross]); inc[0] -= q.gross - q.net
        out.append((q.t, q.net, q.size, np.r_[T[a:z], q.t_out] // H, q.size * inc))
    return out


if __name__ == "__main__":
    for name, risk in (("v2.3", .1), ("s1.5", .2)):
        r = [x for y in lab.pmap(job, [(name, s) for s in EIGHT], 5) for x in y]; print(f"\n{name} at {risk}%, eight coins")
        for y in range(2018, 2027 if WHERE == "all" else 2026):
            lo, hi = MS(f"{y}-01-01"), MS(f"{y + 1}-01-01"); p = np.zeros((hi - lo) // H + 1); q = [x for x in r if lo <= x[0] < hi]
            for x in r: k = (x[3] >= lo // H) & (x[3] < hi // H); np.add.at(p, x[3][k] - lo // H, x[4][k])
            e = np.cumsum(p) * risk; w = sum(x[2] for x in q); print(f"{y}: {len(q):4d} trades, won {100 * np.mean([x[1] > 0 for x in q]) if q else 0:3.0f}%, {sum(x[1] * x[2] for x in q) / w if w else 0:+.2f} R per unit of risk, account {e[-1]:+.1f}%, deepest fall {(np.maximum.accumulate(np.r_[0, e])[1:] - e).max():.1f}%")
