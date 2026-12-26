"""Shorts study, part 5: short after a failed rebound instead of on new lows. Discovery data, 1h.

    python shorts_rebound.py

Four ways to say "a rebound inside a downtrend has just failed", all with the exits of the 20-day breakout (stop 3, trail 8 ATR
of 1h) and compared with random shorts that have the same trend condition and the same exits:
  A  4h trend down, first close back below the 1h EMA50
  B  4h trend down, RSI14 of 1h was at 60 or more in the last 12 hours, first close with RSI below 50
  C  own daily trend not up, 4h trend at least 2 of 3 up, first close below the 1h EMA200 (the pullback rule, looser)
  D  own daily trend down, price got 1 daily ATR above its 72-hour low, first close below the low of the 24 hours before
"""
from shorts_core import *
from shorts_yardstick import pooled


def entries(b, R):
    c = b["c"]; E50, E200, rsi = lab.ema(c, 50), lab.ema(c, 200), lab.rsi(c); f1 = lambda x: lab.shift(x, 1)
    q3 = C.ind(b, "4h", lambda x: (np.sign(x["c"] - lab.ema(x["c"], 50)) + np.sign(lab.ema(x["c"], 20) - lab.ema(x["c"], 50)) + np.sign(x["c"] - lab.ema(x["c"], 200))) / 3)
    was = lambda m, k: pd.Series(m.astype(float)).rolling(k, min_periods=1).max().to_numpy() > 0
    ll24 = f1(lab.lowest(b["l"], 24)); below = c < ll24
    with np.errstate(invalid="ignore"):
        return dict(A=(R["h4"] == -1) & (c < E50) & (f1(c) >= f1(E50)),
                    B=(R["h4"] == -1) & (rsi < 50) & (f1(rsi) >= 50) & was(rsi >= 60, 12),
                    C=np.isfinite(R["d"]) & (R["d"] < 1) & (q3 > .3) & (c < E200) & (f1(c) >= f1(E200)),
                    D=(R["d"] == -1) & below & ~(np.nan_to_num(f1(below.astype(float))) > 0) & was(c - lab.lowest(b["l"], 72) >= R["DA"], 24))


REG = dict(A=("4h down", lambda R: R["h4"] == -1), B=("4h down", lambda R: R["h4"] == -1),
           C=("own daily not up", lambda R: np.isfinite(R["d"]) & (R["d"] < 1)), D=("own daily down", lambda R: R["d"] == -1))

if __name__ == "__main__":
    B = Bench(); M = {s: entries(B.B[s], B.R[s]) for s in B.B}
    for k, (nm, f) in REG.items():
        sig = {s: pd.DataFrame(dict(i=np.flatnonzero(M[s][k] & B.R[s]["ok"] & np.isfinite(B.R[s]["A1"])), dir=-1)) for s in B.B}
        t = B.run(sig, "breakout", "short"); show(f"short after a failed rebound {k}", t, dict(entry=k))
        z = lab.diff(t, pooled(B, f, "breakout", seeds=10)); print(f"      minus random shorts, {nm}: {z['diff']:+.3f} [{z['lo']:+.2f},{z['hi']:+.2f}] chance it is better {z['p_better']:.2f}")
