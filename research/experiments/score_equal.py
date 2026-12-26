"""Compact score with equal weights: pick up to m readings in the fit years, average them, judge on the next year.
    python score_equal.py 1h      the main version (8 readings, 2-day move, top tenth) and its neighbours
"""
from score_candle import *

if __name__ == "__main__":
    tf = sys.argv[1]
    G = pd.read_parquet(os.path.join(TMP, f"grid_{tf}.parquet")); K = ["x_" + c for c in SAME if c in ODD]
    M, o = walk(G, K, "y48", "equal"); table(o)
    for share in (.8, .9, .95): trade("equal 8, 2-day", tf, M, share)
    trade("equal 8, 2-day", tf, M, .9, cross=True)
    for name, target, m in (("equal 8, 1-day", "y24", 8), ("equal 8, 3-day", "y72", 8), ("equal 4, 2-day", "y48", 4), ("equal 12, 2-day", "y48", 12)):
        M2, o2 = walk(G, K, target, "equal", show=False, m=m); print(name); table(o2); trade(name, tf, M2)
    a = G["t"].to_numpy() >= lab.START
    q = fit(G, K, "y48", "equal", a); print("picked on all five years:", {c[2:]: round(float(v), 3) for c, v in zip(K, q["w"]) if v})
