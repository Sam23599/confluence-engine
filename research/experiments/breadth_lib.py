"""Shared helpers of the breadth experiments: load the tables, turn a mask into counted trades, and compare with yardsticks."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import pandas as pd
import lab
from breadth_table import OUT

FAM = "breadth"


def load(name="falls", tf="5m"):
    d = pd.read_parquet(f"{OUT}/{name}_{tf}.parquet")
    for q in ("sym", "tf", "why"): d[q] = d[q].astype(str)
    d["share"] = (d.n75 + (d.f4 >= .75)) / (d.nc + 1)          # share of all coins (this one included) down 0.75 daily ATR in 4 hours
    d["ex4"] = d.f4 - d.B_f4                                    # own fall minus Bitcoin's, each in its own daily ATRs
    d["yr"] = pd.to_datetime(d.t, unit="ms").dt.year
    return d


def take(d, mask, name, params=None, fam=FAM, quiet=False, more=True):
    """Trades of a mask with one position at a time per coin, counted in the registry."""
    tr = lab.one_at_a_time(d[np.asarray(mask, bool)])
    lab.trial(fam, name, tr, params, quiet=quiet)
    if more and not quiet: print("      ", detail(tr))
    return tr


def ok(tr): return tr[tr.filled & (tr.why != "END")]


def detail(tr):
    t = ok(tr)
    if len(t) < 5: return "-"
    f = lambda m: f"{t[m].net.mean():+.3f}({int(m.sum())})" if m.sum() else "-"
    wk = t.t // lab.WEEK; z = t.groupby(wk).net.sum().sort_values(ascending=False)
    day = t.groupby(t.t // 86_400_000).net.sum()
    return (f"20-22 {f(t.yr <= 2022)}  23-24 {f(t.yr >= 2023)} | " + " ".join(f"{y}:{t[t.yr == y].net.mean():+.2f}" for y in sorted(t.yr.unique()))
            + f" | without best 5 weeks {t[~wk.isin(z.index[:5])].net.mean():+.3f} | R/yr all coins {t.net.sum() / 5:+.0f} | per trade {100 * (t.net * t.riskpct).mean():+.2f}% of price | worst day {day.min():+.1f} R")


def matched(d, n, col="f4", base=None, name="", quiet=False):
    """The plain rule 'own fall >= k, own daily trend up' with k chosen so that it gives about n trades: the yardstick a
    context filter has to beat, because simply asking for a deeper fall also raises the result."""
    m0 = (d["T"] == 1) if base is None else base
    lo, hi = .5, 3.0
    for _ in range(14):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if len(lab.one_at_a_time(d[m0 & (d[col] >= k)])) > n else (lo, k)
    return take(d, m0 & (d[col] >= k), f"yardstick {name}: {col} >= {k:.2f}", dict(k=round(k, 3), col=col), fam="breadth-yardstick", quiet=quiet, more=not quiet), k


def versus(a, b, txt=""):
    q = lab.diff(a, b); print(f"        gap {txt}: {q['diff']:+.3f} R [{q['lo']:+.3f},{q['hi']:+.3f}] better in {100 * q['p_better']:.0f}% of resamples"); return q
