"""A limit on the number of trades open at once (ten coins, first come first served), main 2.3 and scalp 1.5. The question is whether the account earns
more per unit of deepest fall, because then the same comfort allows more risk per trade.     python -m experiments.cap_main [parts ...]
--eight uses the eight coins the scripts start with instead of all coins of the part."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V
from evaluate import PARTS


def job(j):
    name, sym, part = j; where, _, lo, hi = PARTS[part]; v = V.VERSIONS[name]; b = lab.bars(sym, v.chart, where); ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    t = V.backtest(v, ch, first=max(lab.WARMUP[v.chart], int(np.searchsorted(b["t"], lo)))); t = t[t.t < hi].assign(sym=sym); st, n = b["step"], (hi - lo) // b["step"] + 1; T, C = b["t"], b["c"]; marks = []
    for q in t.itertuples():                                            # value of the trade at every close while it is open
        a, z = np.searchsorted(T, q.t_in), np.searchsorted(T, q.t_out); rk = abs(q.ref - q.stop)
        inc = np.diff(np.r_[0.0, (C[a:z] - q.entry) * q.dir / rk, q.gross]); inc[0] -= q.gross - q.net; h = ((np.r_[T[a:z], q.t_out] - lo) // st).astype(int); ok = h < n; marks.append((h[ok], q.size * inc[ok]))
    return t, marks


EIGHT = [c + "USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]

if __name__ == "__main__":
    import scoreboard                                                       # adds the locked-box parts
    eight = "--eight" in sys.argv
    for part in [a for a in sys.argv[1:] if a != "--eight"] or ["discovery"]:
        for name, caps in (("v2.3", (99, 8, 6, 5, 4, 3, 2)), ("s1.5", (99, 6, 4, 3, 2))):
            lo, hi = PARTS[part][2:]; st = V.STEP[V.VERSIONS[name].chart]; r = lab.pmap(job, [(name, s, part) for s in PARTS[part][1] if not eight or s in EIGHT], 5)
            t = pd.concat([x[0] for x in r], ignore_index=True); marks = [m for x in r for m in x[1]]; order = np.lexsort((t.sym, t.t_in)); yrs = (hi - lo) / (365.25 * 86_400_000); print("==", part, name, "eight coins" if eight else "")
            for cap in caps:
                keep, open_ = [], []
                for k in order:
                    q = t.iloc[k]; open_ = [e for e in open_ if e > q.t_in]
                    if len(open_) < cap: keep.append(k); open_.append(q.t_out)
                p = np.zeros((hi - lo) // st + 1)
                for k in keep: np.add.at(p, marks[k][0], marks[k][1])
                eq = np.cumsum(p); fall = (np.maximum.accumulate(eq) - eq).max(); wk = np.add.reduceat(p, np.arange(0, len(p), 7 * 86_400_000 // st)); x = t.iloc[keep].assign(tf="x", filled=True)
                s = lab.trial("cap", f"{part} {name} at most {cap}", x, dict(cap=cap), where=part, quiet=True)
                print(f"at most {cap:2d} open: {s['n']:5d} trades {s['net']:+.3f} R each | {eq[-1] / yrs:6.1f} R a year, deepest fall {fall:5.1f} R, profit / fall {eq[-1] / yrs / fall:.2f}, Sharpe {wk.mean() / wk.std() * np.sqrt(52.18):.2f}")
