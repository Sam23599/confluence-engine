"""Three ideas for a later version get their first honest test when the locked box is opened. Their rules were fixed on 26 December 2026 at 08:24, before the
opening. Nothing from here goes into main 2.3 or scalp 1.5; an idea that passes its mark is worth building and following live, no more.

1  more scalps     scalp 1.5 with a trigger of 1.0 instead of 1.25 daily ATRs in a daily uptrend.             Mark: at least +0.10 R, 90% range above zero
2  calm breakouts  main 2.3, but a 20-day breakout counts only if the 1-hour ATR in % of the price is not among the highest third of its last 720 values.
                   Mark: at least 0.05 R per unit of risk better than the same trades without that filter
3  crowd           against Binance's long/short account ratio at its 30-day extremes for 24 hours (rule "crowd 2%" in oi_finalists.py), 17 known coins.
                   Mark: at least +0.05 R with t >= 2, and better than price alone at the same number of trades

    python -m experiments.next_ideas lock-2026         (after open_lockbox.py, and get_metrics.py for idea 3)
    python -m experiments.next_ideas discovery         (rehearsal; valid-time and valid-coins work too)"""
import os, sys
from dataclasses import replace
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab, engine_v2 as V, scoreboard
from evaluate import PARTS, trades
from experiments.final_main_filters import rule
from experiments import oi_core as O
from experiments.oi_crowd import cut
from experiments.oi_crowd2 import signals
from experiments.oi_finalists import run


def scalp(j):
    up, part, c = j; where, _, lo, hi = PARTS[part]; b = lab.bars(c, "5m", where); v = replace(V.VERSIONS["s1.5"], fall_up=up)
    t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=max(lab.WARMUP["5m"], int(np.searchsorted(b["t"], lo))), keep_open=True); return t[t.t < hi].assign(sym=c, tf="5m", filled=True)


def line(name, t, part, w=None):
    """Average per unit of risk with its 90% range from whole weeks."""
    t = t[t.filled & (t.why != "END")]; w = np.ones(len(t)) if w is None else w(t); lab.trial("next ideas", f"{part} {name}", t, where=part, quiet=True)
    k, inv = np.unique(t.t.to_numpy() // lab.WEEK, return_inverse=True); S, N = np.bincount(inv, w * t.net), np.bincount(inv, w); m = np.random.default_rng(1).multinomial(len(k), np.full(len(k), 1 / len(k)), 4000); b = (m @ S) / np.maximum(m @ N, 1e-9)
    mean = S.sum() / N.sum(); se = np.sqrt(((S - mean * N) ** 2).sum()) / N.sum() * np.sqrt(len(k) / max(len(k) - 1, 1))
    print(f"  {name:34s} {len(t):5d} trades in {len(k):3d} weeks, won {100 * (t.net > 0).mean():.0f}%, {mean:+.3f} R [{np.percentile(b, 5):+.3f}, {np.percentile(b, 95):+.3f}] t {mean / se:+.1f}", flush=True)


if __name__ == "__main__":
    for part in sys.argv[1:] or ["discovery"]:
        coins = PARTS[part][1]; print(f"== {part}, {len(coins)} coins")
        for up in (1.25, 1.0): line(f"scalp 1.5, trigger {up}", pd.concat(lab.pmap(scalp, [(up, part, c) for c in coins], 5)), part)
        half = lambda t: np.where(t.dir == 1, 1.0, .5)
        for nm, kw in (("main 2.3", {}), ("main 2.3, calm breakouts only", dict(calm=.67))): line(nm, trades(rule, "1h", part, 5, p30=True, b30=True, **kw), part, half)
        known = "lock-2026-known" if part == "lock-2026" else part
        t = run("crowd 2%", known); line("crowd 2%", t, known); line("price alone, as many trades", cut(signals("price", .7, 24, 3.0, part=known), len(t))[0], known)
        r = [O.random_entries(known, s, hold_h=24, stop=3.0, draws=6) for s in (1, -1)]; share = (t.dir == 1).mean(); print(f"  random entries, same sides          {share * r[0].net.mean() + (1 - share) * r[1].net.mean():+.3f} R")
