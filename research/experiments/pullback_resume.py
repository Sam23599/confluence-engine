"""Pullback family, step 6: neighbours of the textbook deep pullback (daily trend up, 4h trend turned down, then the chart
closes back above the 1h EMA200), and where the wide trailing stop stops helping.

    python pullback_resume.py
"""
import os
import pandas as pd
import pullback_core as P
from pullback_screen import show, OUT
from pullback_plateau import var, sweep

DEEP = "1d, 4h against"
JOBS = {"1h": {"reclaim200 | trend 1d | stop3 trail8": var("reclaim200", "1d"),
               "reclaim200 | trend none | stop3 trail8": var("reclaim200", "none"),
               "reclaim150 | trend 1d, 4h against | stop3 trail8": var("reclaim150", DEEP),
               "reclaim250 | trend 1d, 4h against | stop3 trail8": var("reclaim250", DEEP),
               "reclaim200 | trend 1d, 4h against | stop3 trail6": var("reclaim200", DEEP, trail=6),
               "reclaim200 | trend 1d, 4h against | stop3 trail12": var("reclaim200", DEEP, trail=12),
               "reclaim200 | trend 1d, 4h against | stop4 trail8": var("reclaim200", DEEP, stop=4)},
        "15m": {"reclaim200_1h | trend 1d, 4h against | stop3 trail8": var("reclaim200_1h", DEEP),
                "sweep20 | trend 4h depth>=2 | stop3 trail16": sweep(trail=16),
                "sweep20 | trend 4h depth>=2 | stop3 trail20": sweep(trail=20)},
        "5m": {"reclaim200_1h | trend 1d, 4h against | stop3 trail8": var("reclaim200_1h", DEEP)}}

if __name__ == "__main__":
    for tf, V in JOBS.items():
        T = P.grid(tf, V)
        print("===", tf); show(tf, V, T, {}, "resume")
        pd.concat([t.assign(variant=n) for n, t in T.items()]).to_parquet(os.path.join(OUT, f"pullback_resume_{tf}.parquet"))
