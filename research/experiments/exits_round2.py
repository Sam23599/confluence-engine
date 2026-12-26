"""Round 2: plans with two take-profit marks built on the slow exits that won round 1, and the neighbours of those exits.

    python exits_round2.py 1h trend ["plan name;plan name"]

Stop and trail are measured in 1-hour ATRs on every chart, so a plan means the same thing on 5m, 15m and 1h.
"then even" = the stop moves to the entry price once the first mark has been reached.
"""
import os, sys
import exits_bench as X
from exits_bench import Plan

OUT = os.environ.get("EXITS_OUT", "/tmp")
T = 1 / 3
H = dict(unit="1h")
PLANS = {
    # neighbours of the slow trails
    "stop 3 trail 14": Plan(stop=3, trail=14, **H), "stop 4 trail 10": Plan(stop=4, trail=10, **H), "stop 6 trail 14": Plan(stop=6, trail=14, **H),
    "stop 6 trail 10": Plan(stop=6, trail=10, **H),
    # stop 3 ATR
    "s3 half 1.25R, rest trail 10": Plan(stop=3, trail=10, tp1=1.25, f1=.5, **H),
    "s3 half 1R then even, rest trail 10": Plan(stop=3, trail=10, tp1=1, f1=.5, be=1, **H),
    "s3 third 1R then even, third 4R, rest trail 10": Plan(stop=3, trail=10, tp1=1, f1=T, tp2=4, f2=T, be=1, **H),
    "s3 third 2R, third 5R, rest trail 10": Plan(stop=3, trail=10, tp1=2, f1=T, tp2=5, f2=T, **H),
    "s3 half 1.5R, half 5R, trail 10": Plan(stop=3, trail=10, tp1=1.5, f1=.5, tp2=5, f2=.5, **H),
    # stop 6 ATR (1R is twice as far, so the marks sit at half the multiple)
    "s6 half 1R, rest trail 10": Plan(stop=6, trail=10, tp1=1, f1=.5, **H),
    "s6 third 1R, third 3R, rest trail 10": Plan(stop=6, trail=10, tp1=1, f1=T, tp2=3, f2=T, **H),
    "s6 third 1R then even, third 3R, rest trail 10": Plan(stop=6, trail=10, tp1=1, f1=T, tp2=3, f2=T, be=1, **H),
    "s6 half 0.75R, rest trail 10": Plan(stop=6, trail=10, tp1=.75, f1=.5, **H),
    "s6 half 1R, half 3R, trail 10": Plan(stop=6, trail=10, tp1=1, f1=.5, tp2=3, f2=.5, **H),
}

if __name__ == "__main__":
    tf, kind = sys.argv[1], sys.argv[2]
    names = sys.argv[3].split(";") if len(sys.argv) > 3 else list(PLANS)
    plans = {n: PLANS[n] for n in names}
    res = X.run(tf, kind, plans)
    d = X.report(tf, kind, plans, res)
    tag = f"r2_{tf}_{kind}" + ("" if len(sys.argv) < 4 else "_pick")
    d.drop(columns="by_year").to_csv(os.path.join(OUT, tag + ".csv"), index=False)
    X.pd.concat([t.assign(plan=n) for n, t in res.items()], ignore_index=True).to_parquet(os.path.join(OUT, tag + ".parquet"))
