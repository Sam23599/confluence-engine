"""The readings must not change when later candles are removed: rebuild them on candles cut at random moments and compare."""
from mlscalp_data import *

if __name__ == "__main__":
    bad = 0; rng = np.random.default_rng(4)
    for sym in ("ETHUSDT", "SOLUSDT"):
        b, btc = lab.bars(sym, "5m"), lab.bars("BTCUSDT", "5m"); z = load(sym, "X", "names")
        for i in rng.integers(300_000, len(b["t"]) - 1000, 6):
            cut = lambda a, t: {k: (x[a["t"] <= t] if isinstance(x, np.ndarray) else x) for k, x in a.items()}
            X = readings(cut(b, b["t"][i]), cut(btc, b["t"][i]))
            for j, k in enumerate(z["names"]):
                p, q = float(X[k][-1]), float(z["X"][i, j])
                if not ((np.isnan(p) and np.isnan(q)) or abs(p - q) <= 1e-3 * max(1, abs(q))):
                    bad += 1; print("DIFF", sym, i, k, p, q)
    print("cut points 12, readings", len(z["names"]), "differences", bad)
