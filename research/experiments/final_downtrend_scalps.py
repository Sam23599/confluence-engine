"""Is there any 5m/15m scalp worth taking while the daily trend is fully down? Buys of large falls by size, and falls in a hot
market (1h ATR at least 2-3% of price), judged on discovery, 2025 and the seven other coins."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import candidates as C, lab
from evaluate import run


def down_fall(b, btc, k=1.5, stop=1.5, hold_h=4, marks=False, look_h=4):
    c, st = b["c"], b["step"]; n, m = int(look_h * C.H // st), int(hold_h * C.H // st)
    D, U, S = C.ind(b, "1d", lambda x: lab.atr(x["h"], x["l"], x["c"])), C.atr1h(b), C.ind(b, "1d", C.daily_up)
    f = lab.shift(c, n) - c; i = np.flatnonzero((S == -1) & (f >= k * D) & np.isfinite(U)); r = stop * U[i]
    ev = pd.DataFrame(dict(i=i, dir=1, sl=c[i] - r))
    if marks: ev["tp1R"], ev["tp2R"] = .25 * f[i] / r, .75 * f[i] / r
    return ev, lab.Exits(0, .5 if marks else 0, 0, m, be1=marks), U


def down_hot(b, btc, floor=.03, size=1.0, hold_h=4):
    c = b["c"]; U, S = C.atr1h(b), C.ind(b, "1d", C.daily_up); x = lab.htf_pine(b, "1h"); ref = lab.up(x["c"], x["map"])
    hot = (S == -1) & (U / c >= floor) & (ref - c >= size * U); hr = b["t"] // C.H
    first = hot & ~pd.Series(hot).groupby(hr).shift(1, fill_value=False).groupby(hr).cummax().to_numpy()
    i = np.flatnonzero(first & np.isfinite(U))
    return pd.DataFrame(dict(i=i, dir=1, sl=c[i] - 1.5 * U[i])), lab.Exits(0, 0, 0, int(hold_h * C.H // b["step"])), U


if __name__ == "__main__":
    cases = [(f"fall {k} in 4h", down_fall, dict(k=k)) for k in (1.0, 1.25, 1.5, 2.0, 2.5)] + [("fall 1.5, two marks", down_fall, dict(k=1.5, marks=True)),
             ("fall 2.0, two marks", down_fall, dict(k=2.0, marks=True)), ("fall 1.5 in 24h", down_fall, dict(k=1.5, look_h=24)), ("fall 2.5 in 24h", down_fall, dict(k=2.5, look_h=24)),
             ("hot 3%, 1 ATR", down_hot, {}), ("hot 2%, 1.5 ATR", down_hot, dict(floor=.02, size=1.5)), ("hot 2%, 2.5 ATR", down_hot, dict(floor=.02, size=2.5))]
    for name, fn, kw in cases:
        out = []
        for part in ("discovery", "valid-time", "valid-coins"):
            t = run(f"downtrend {name}", fn, "5m", part, family="final-down", quiet=True, workers=5, **kw); r = lab.summary(t)
            f = t[t.filled & (t.why != "END")]; wk = f.groupby(f.t // lab.WEEK).net.sum().sort_values(ascending=False); left = f[~(f.t // lab.WEEK).isin(wk.index[:5])]
            out.append(f"{r.get('net', 0):+.3f} t {r.get('t', 0):+.1f} win {r.get('win', 0):.0f}% n {r['n']:4d} w/o best 5 wks {left.net.mean() if len(left) else 0:+.2f}")
        print(f"{name:22s} | " + " | ".join(out), flush=True)
