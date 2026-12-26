"""Features and signals must not change when later candles are removed.   python test_no_lookahead.py"""
import numpy as np
import pandas as pd
import lab, feats


def check(sym="ETHUSDT", tfs=("5m", "15m", "1h"), cuts=6, tail=60_000):
    bad_total = 0
    for tf in tfs:
        full_b, btc_b = lab.bars(sym, tf), lab.bars("BTCUSDT", tf)
        rng = np.random.default_rng(11)
        n = len(full_b["c"]); lo = n - tail if n > tail + 5000 else n // 2
        orig = lab.bars
        def cut_bars(c_t):
            def f(s, tf_=tf, where="discovery"):
                b = orig(s, tf_, where); k = (b["t"] <= c_t) & (b["t"] >= full_b["t"][max(lo - 40_000, 0)])
                return {x: (y[k] if isinstance(y, np.ndarray) else y) for x, y in b.items()}
            return f
        lab.bars = cut_bars(full_b["t"][-1]); ref = feats.build(sym, tf, btc=feats.build("BTCUSDT", tf)); lab.bars = orig
        for ct in rng.integers(lo, n - 500, cuts):
            t = full_b["t"][ct]
            lab.bars = cut_bars(t); d = feats.build(sym, tf, btc=feats.build("BTCUSDT", tf)); lab.bars = orig
            a, r = d.iloc[-1], ref[ref.t == t].iloc[0]
            for col in d.columns:
                x, y = float(a[col]), float(r[col])
                same = (np.isnan(x) and np.isnan(y)) or abs(x - y) <= 1e-4 * max(1, abs(y))
                if not same:
                    bad_total += 1
                    print("DIFF", tf, pd.to_datetime(t, unit="ms"), col, x, y)
        print(tf, "checked", cuts, "cut points,", len(d.columns), "columns")
    print("differences:", bad_total)
    return bad_total


if __name__ == "__main__":
    raise SystemExit(1 if check() else 0)
