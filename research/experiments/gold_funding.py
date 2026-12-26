"""The exam on gold, silver and oil (commodities.py) once more, with funding for longs.

Added on 26 December 2026, after what_is_left.py had shown what funding does to gold and silver. The exam counted fees and spread, not funding, so its pass was too kind.
Gold futures with funding exist only since December 2025. In 2026 they took about 0.01% per 8 hours on average, most of it in the gold rush until March, and about
half of that since July. For the years before both rates are assumed here; shorts get nothing, although a real contract would pay them, so the truth is a little better.
    python -m experiments.gold_funding"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, engine_v2 as V
from experiments.commodities import stats, verdict

H, MARKETS, WHERE = 3_600_000, ["XAUUSD", "XAGUSD", "WTIUSD", "BCOUSD"], os.path.join(os.environ.get("METALS_OUT", ""), "commodities")


def job(s):
    b = lab.bars(s, "1h", WHERE); t = V.backtest(V.VERSIONS["v2.3"], {k: b[k] for k in "tohlc"} | dict(step=H), first=lab.WARMUP["1h"]); far = (t.ref - t.stop).abs() / t.ref
    times = t.t_out // (8 * H) - t.t_in // (8 * H); t["0"] = t.gross - .0006 / far                   # closed hours count too: the futures never close
    for rate in ("0.005", "0.01"): t[rate] = t["0"] - np.where(t.dir == 1, times * float(rate) / 100 / far, 0)
    return t.assign(sym=s)


if __name__ == "__main__":
    t = pd.concat(lab.pmap(job, MARKETS, 4), ignore_index=True); print(f"{'':24s}{'funding per 8 h':>16s}   average per unit of risk")
    for name, g in (("all four", t), ("gold and silver", t[t.sym.str.startswith("XA")]), ("gold", t[t.sym == "XAUUSD"]), ("silver", t[t.sym == "XAGUSD"])):
        for rate in ("0", "0.005", "0.01"): a, lo, hi, w = stats(g, g[rate].to_numpy()); print(f"{name:24s}{rate + '%':>16s}   {a:+.3f} [{lo:+.3f}, {hi:+.3f}]  {verdict(a, lo, hi, w)}")
