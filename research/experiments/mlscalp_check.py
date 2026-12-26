"""Final checks of fast fall with volume (mlscalp_rule.py) against the plain fast fall: three periods, both charts, late entry, one entry per
fall, neighbours, costs, and how bunched the trades are."""
from mlscalp_fast import *
from mlscalp_final import halves, S0
import candidates
from mlscalp_rule import fall_volume
from evaluate import trades as bench

FV = lambda d, base=1.0, deep=4 / 3, volx=4.0: UP(d) & ((S0(d) >= deep) | ((S0(d) >= base) & (np.nan_to_num(d["vol_15m"]) >= volx)))
PLAIN = lambda d: UP(d) & (S0(d) >= 1)


def log(name, tr, **p): lab.trial("mlscalp", name, tr, p, quiet=True); print(text(name, tr), flush=True); return tr


def locked(T, rule, h=4):
    """one entry per fall: after any entry the coin is left alone until 4 hours have passed, also after a stop"""
    old = [d["ex"] for d in T.d]; k = bars_in(dict(step=T.step), h)
    for d in T.d: d["ex"] = np.maximum(d["ex"], np.arange(len(d["ex"])) + k + 1)
    m = [greedy_idx(d, rule) for d in T.d]
    for d, e in zip(T.d, old): d["ex"] = e
    return pd.concat([frame_of(T, d, i) for d, i in zip(T.d, m)], ignore_index=True)


def greedy_idx(d, rule):
    with np.errstate(invalid="ignore"): i = np.flatnonzero(d["ok"] & rule(d))
    return i[greedy(i, d["ex"])]


def frame_of(T, d, i): return pd.DataFrame(dict(sym=d["sym"], tf=T.tf, i=i, t=d["t"][i], dir=1, gross=d["gross"][i], net=d["net"][i], yard=d["yard"][i], edge=d["net"][i] - d["yard"][i], filled=True, why=np.where(d["why"][i], "SL", "TIME"),
                                                                    exit_i=d["ex"][i], hold_h=(d["ex"][i] - d["fill"][i] + 1) * T.step / 3.6e6, riskpct=d["riskpct"][i], T=d["T"][i]))


if __name__ == "__main__":
    for tf in ("5m", "15m"):
        T = Table(tf); tr = log(f"{tf} FAST FALL + VOLUME", T.trades(FV), base=1.0, deep=1.333, volx=4); k = T.match(S0, UP, len(tr)); ref = log(f"{tf} plain fall >= {k:.2f}, same number", T.trades(lambda d: UP(d) & (S0(d) >= k)), k=round(k, 3))
        print("      vs plain", halves(tr, ref)); y = pd.to_datetime(tr.t, unit="ms").dt.year
        print("      by year", " ".join(f"{q}:{tr.net[y == q].mean():+.2f}({(y == q).sum()})" for q in range(2020, 2025)), "| by coin", " ".join(f"{s[:-4]}{g.net.mean():+.2f}({len(g)})" for s, g in tr.groupby("sym")))
        b = bench(fall_volume, tf, "discovery", 2); b = b[b.filled & (b.why != "END")]; print(f"      written independently on the bench: {len(b)} trades, net {b.net.mean():+.4f} (here {len(tr)}, {tr.net.mean():+.4f})")
        print("      cost 0.10/0.14/0.20/0.25/0.40%:", " ".join(f"{(tr.gross - x / 100 / tr.riskpct).mean():+.3f}" for x in (.10, .14, .20, .25, .40)), f"| stop {100 * tr.riskpct.median():.1f}% away, stopped out {100 * (tr.why == 'SL').mean():.0f}%, per trade {100 * (tr.net * tr.riskpct).mean():+.2f}% of price")
        if tf == "5m":
            print("      what the volume rule leaves out:"); log("5m fall 1-1.33, quiet volume", T.trades(lambda d: PLAIN(d) & ~FV(d)), base=1.0, deep=1.333, volx=-4)
            log("5m plain fall >= 1, one entry per 4h", locked(T, PLAIN), lock=4); log("5m FAST FALL + VOLUME, one entry per 4h", locked(T, FV), lock=4)
            for x in (3, 6): log(f"5m FF+V volume {x}x", T.trades(lambda d: FV(d, volx=x)), volx=x)
            log("5m FF+V base .8 deep 1.2", T.trades(lambda d: FV(d, base=.8, deep=1.2)), base=.8, deep=1.2)
            wk = tr.groupby(tr.t // lab.WEEK).net.sum(); four = tr.groupby(tr.t // (4 * HOUR)).agg(n=("sym", "nunique"), r=("net", "sum")); eq = tr.sort_values("t").net.cumsum()
            print(f"      weeks with a trade {len(wk)} of 261, up {100 * (wk > 0).mean():.0f}%, worst {wk.min():+.1f}R | 4-hour windows {len(four)}, five or more coins at once {100 * (four.n >= 5).mean():.0f}%, worst window {four.r.min():+.1f}R | deepest fall of the running total {(eq - eq.cummax()).min():.1f}R of {eq.iloc[-1]:+.0f}R")
    for late in (1, 3):
        b = bench(fall_volume, "5m", "discovery", 2, late=late); lab.trial("mlscalp", f"5m FF+V entered {late} candles late", b, dict(late=late))
    T = Table("5m", y0=2018, y1=2019); tr = T.trades(FV); s = lab.trial("mlscalp", "5m 2018-19 FAST FALL + VOLUME", tr, dict(period="2018-2019")); p = T.trades(PLAIN); print("      vs plain fall >= 1", lab.diff(tr, p), f"plain n {len(p)} net {p.net.mean():+.3f}")
