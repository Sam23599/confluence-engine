"""Signals of the finalists must not change when later candles are removed.   python experiments/ceiling_check.py"""
import ceiling_final as R
from ceiling_data import *

if __name__ == "__main__":
    real = lab.bars; bad = n = 0; rng = np.random.default_rng(2)
    rules = dict(A=R.A, B=R.B, C=R.C, D=R.D, E=R.E, F=R.F)
    def clear():
        R.raw.__defaults__[-1].clear()
    for s in ("ETHUSDT", "SOLUSDT", "BTCUSDT"):
        clear(); full = {k: dict(zip(*f(s))) for k, f in rules.items()}
        for cut in rng.integers(int(pd.Timestamp("2022-03-01").timestamp()), int(pd.Timestamp("2024-11-01").timestamp()), 6) // 14400 * 14400 * 1000:
            def short(sym, tf="15m", where="discovery"):
                b = real(sym, tf, where); k = b["t"] + b["step"] <= cut; return {q: (v[k] if isinstance(v, np.ndarray) else v) for q, v in b.items()}
            lab.bars = short; clear()
            for k, f in rules.items():
                got = dict(zip(*f(s))); want = {a: b for a, b in full[k].items() if a <= cut}; n += len(want)
                bad += sum(got.get(a) != b for a, b in want.items()) + sum(a not in want for a in got)
            lab.bars = real
    print("signals compared", n, "differences", bad)
