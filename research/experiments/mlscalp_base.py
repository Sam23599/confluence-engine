"""The yardsticks: the plain fast-fall buy and random buys / sells with the same exits, on 5m and 15m."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import lab, candidates as C
from evaluate import run

if __name__ == "__main__":
    for tf in ("5m", "15m"):
        for k in (.8, 1.0, 1.25):
            run(f"fast_fall k{k}", C.fast_fall, tf, family="mlscalp", workers=2, k=k)
        run("random buys, daily uptrend", C.random_fall, tf, family="mlscalp", workers=2)
