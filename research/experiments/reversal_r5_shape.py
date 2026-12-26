"""Round 5: strength 1.0 (fall of one daily ATR within 4 hours, daily trend up). Which exit, and does it carry to 5m and 1h?
Also prints how much depends on the best few weeks and what each coin did."""
from reversal_run import *


def robust(tr, name):
    t = tr[tr.filled & (tr.why != "END")]; wk = t.t // lab.WEEK
    s = t.groupby(wk).net.sum().sort_values(ascending=False)
    cut = lambda n: t[~wk.isin(s.index[:n])].net.mean()
    print(f"  {name}: weeks traded {len(s)}, net without best 5 weeks {cut(5):+.3f}, without best 10 {cut(10):+.3f}; median stop {100 * t.riskpct.median():.2f}% of price;"
          f" net at 0.25% cost {(t.gross - .0025 / t.riskpct).mean():+.3f}, at 0.40% {(t.gross - .0040 / t.riskpct).mean():+.3f}")
    print("   ", " ".join(f"{k[:-4]}:{v:+.2f}" for k, v in t.groupby("sym").net.mean().items()))


if __name__ == "__main__":
    B = dict(tf="15m", ev=[("mv4", 1.0)], side=1, trend="up1d", stop=1.5, hold=4, base=True)
    v = lambda name, **k: dict(B, name=name, **k)
    V = [v("15m k1 hold12", hold=12), v("15m k1 hold24", hold=24), v("15m k1 hold48", hold=48),
         v("15m k1 stop1 hold12", stop=1, hold=12), v("15m k1 stop2.5 hold12", stop=2.5, hold=12),
         v("15m k1 target2R hold24", tp=2, hold=24), v("15m k1 trail2U hold48", trail=2, hold=48), v("15m k1 trail3U hold48", trail=3, hold=48),
         v("5m k1 hold4", tf="5m"), v("5m k1 hold24", tf="5m", hold=24), v("5m k1.25 hold4", tf="5m", ev=[("mv4", 1.25)]),
         v("1h k1 hold4", tf="1h"), v("1h k1 hold24", tf="1h", hold=24), v("1h k1.25 hold24", tf="1h", hold=24, ev=[("mv4", 1.25)])]
    R = run("r5", V, years=True)
    print()
    r4 = pd.read_pickle(f"{OUT}/r4.pkl"); r3 = pd.read_pickle(f"{OUT}/r3.pkl")
    robust(r3["15m mv4 .8 long up1d stop1.5 hold4"], "15m k.8 hold4"); robust(r4["15m long up1d hold4 k1"], "15m k1 hold4"); robust(r4["5m long up1d hold4"], "5m k.8 hold4")
    for k in ("15m k1 hold24", "5m k1 hold4", "5m k1 hold24", "1h k1 hold24"):
        robust(R[k], k)
