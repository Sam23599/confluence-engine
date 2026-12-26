"""Quick, exact evaluation of many entry rules that share the same exits.

With a fixed stop and time exit the result of entering at candle i does not depend on the rule, so it is computed once for every
candle with lab.simulate; a rule then only decides which candles are taken, one position at a time per coin. `match` finds the
threshold at which a score makes the same number of trades as the plain fast-fall rule, so rules are compared at equal activity.
The threshold search looks at the number of trades only, never at results.
"""
import numba as nb
from mlscalp_core import *

COLS = ["mv_15m", "mv_30m", "mv_1h", "mv_2h", "mv_4h", "mv_8h", "mv_24h", "tr_1d", "tr_4h", "btc_tr_1d", "btc_1h", "btc_4h", "vol_15m", "vol_1h", "d_rel", "u_d", "rel_4h", "hour", "dd_4h", "dd_20d", "up_20d", "e200_1h"]


@nb.njit(cache=True)
def greedy(idx, ex):
    keep = np.zeros(len(idx), nb.boolean); free = -1
    for k in range(len(idx)):
        if idx[k] >= free: keep[k] = True; free = ex[idx[k]]
    return keep


def _tab(sym, tf, hold, side, stop, y0, y1):
    C = Coin(sym, tf); b, U = C.b, C.U; i = np.arange(len(U)); f = np.isfinite(U)
    r = lab.simulate(b, pd.DataFrame(dict(i=i, dir=side, sl=b["c"] - side * stop * np.where(f, U, 1e-9))), exits(b, hold), atr_series=U)
    old = valid(b) & f & np.isfinite(C.D); ok = old & (C.t >= year_start(y0)) & (C.t < year_start(y1 + 1)); a = int(np.argmax(ok)); z = len(ok) - int(np.argmax(ok[::-1]))
    g = C.month * 4 + C.state; q = f & old & r.filled.to_numpy() & (r.why != "END").to_numpy(); n = g.max() + 1; net = r.net.to_numpy()
    yd = (np.bincount(g[q], net[q], n) / np.maximum(np.bincount(g[q], minlength=n), 1))[g]
    c = b["c"]; n4 = lambda h: max(int(round(h * HOUR / b["step"])), 1)
    d = dict(t=C.t[a:z], ok=(ok & r.filled.to_numpy() & (r.why != "END").to_numpy())[a:z], net=net[a:z], gross=r.gross.to_numpy()[a:z], ex=(r.exit_i.to_numpy() - a)[a:z], yard=yd[a:z],
             why=(r.why == "SL").to_numpy()[a:z], riskpct=r.riskpct.to_numpy()[a:z], fill=(r.fill_i.to_numpy() - a)[a:z], T=C.T[a:z], sym=sym)
    for k in COLS: d[k] = C[k][a:z]
    for h in (1, 2, 4, 8): d[f"st{h}"] = ((lab.ema(c, n4(h)) - c) / C.D).astype("float32")[a:z]                          # distance below an average of h hours
    return d


class Table:
    def __init__(s, tf, hold=4, side=1, stop=STOP, y0=2020, y1=2024):
        s.tf, s.hold, s.side, s.step = tf, hold, side, lab.STEP[tf]
        s.d = lab.pmap(partial(_tab, tf=tf, hold=hold, side=side, stop=stop, y0=y0, y1=y1), lab.MAJORS, 2)
    def take(s, rule, lo=None, hi=None):
        out = []
        for d in s.d:
            with np.errstate(invalid="ignore"): m = d["ok"] & rule(d)
            if lo: m = m & (d["t"] >= year_start(lo)) & (d["t"] < year_start(hi + 1))
            i = np.flatnonzero(m); i = i[greedy(i, d["ex"])]; out.append((d, i))
        return out
    def count(s, rule, lo=None, hi=None): return sum(len(i) for _, i in s.take(rule, lo, hi))
    def trades(s, rule, lo=None, hi=None):
        L = [pd.DataFrame(dict(sym=d["sym"], tf=s.tf, i=i, t=d["t"][i], dir=s.side, gross=d["gross"][i], net=d["net"][i], yard=d["yard"][i], edge=d["net"][i] - d["yard"][i], filled=True,
                               why=np.where(d["why"][i], "SL", "TIME"), exit_i=d["ex"][i], hold_h=(d["ex"][i] - d["fill"][i] + 1) * s.step / 3.6e6, riskpct=d["riskpct"][i], T=d["T"][i])) for d, i in s.take(rule, lo, hi)]
        return pd.concat(L, ignore_index=True)
    def match(s, score, gate, n, lo=None, hi=None, a=-5.0, b=20.0):
        """threshold at which score >= threshold (with the gate) gives n trades"""
        for _ in range(26):
            m = (a + b) / 2
            if s.count(lambda d: gate(d) & (score(d) >= m), lo, hi) > n: a = m
            else: b = m
        return (a + b) / 2


UP = lambda d: d["T"] == 1
ANY = lambda d: np.isfinite(d["mv_4h"])
F = lambda d, k: -np.nan_to_num(d["mv_" + k], nan=99.0)                                       # fall over that time, in daily ATRs (missing = no fall)


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        T = Table(tf); q = T.trades(lambda d: UP(d) & (F(d, "4h") >= 1)); s = lab.summary(q); print(tf, "quick:", lab.line(s))          # must equal candidates.fast_fall
        print(text("   ", q))
