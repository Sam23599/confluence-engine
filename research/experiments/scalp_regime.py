"""Did the scalp fail in 2026 because the market was falling? Its trades split by Bitcoin's last daily close against its 200-day and 50-day average (EMA).
    python -m experiments.scalp_regime        (needs the same data as two_entries.py)

Looked at after the exams, so a finding, not a test. Below the 200-day average the scalp earned nothing on any set of data (208 trades, -0.11 R on average). But 2026 was
lost above it as well (68 trades, -0.21 R). So such a filter would be a small gain and no rescue."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, lab, scoreboard as S, engine_v2 as V
from evaluate import PARTS, MS
SETS={"2020-24, 10 coins (made on)":PARTS["discovery"],"2025, 10 coins (made on)":PARTS["valid-time"],"7 other coins 2020-25 (made on)":PARTS["valid-coins"],"2018-19, 8 coins":PARTS["old-years"],"NEW 10 coins 2020-25":PARTS["lock-older-years"],"NEW 27 coins 2026":PARTS["lock-2026"],"NEW 7 coins 2013-17":("before-2018",[c+"USD" for c in ("BTC","LTC","ETH","ETC","ZEC","XMR","DSH")],MS("2013-04-01"),MS("2018-01-01"))}
def btc(where):
    b=lab.bars("BTCUSD" if where=="before-2018" else "BTCUSDT","1d","all" if where in ("all",) else where if where=="before-2018" else "open"); c=pd.Series(b["c"]); e200=c.ewm(span=200,adjust=False).mean(); e50=c.ewm(span=50,adjust=False).mean(); return b["t"],(c>e200).to_numpy(),(c>e50).to_numpy(),np.arange(len(c))>=200
if __name__=="__main__":
    for n,(w,cs,lo,hi) in SETS.items():
        t=pd.concat([x for x in lab.pmap(S.v2_trades,[("s1.5",c,w,lo,hi) for c in cs],5) if len(x)],ignore_index=True); T,up,up50,ok=btc(w); k=np.searchsorted(T,t.t.to_numpy(),side="right")-2; good=k>=0; k=np.maximum(k,0)
        r=lambda m:(f"{t.net[m].mean():+.2f} ({m.sum():4d}, {len(np.unique(t.t[m]//lab.WEEK)):3d} weeks)" if m.sum() else "-")
        a=up[k]&good; print(f"{n:32s} all {t.net.mean():+.2f} ({len(t)}) | Bitcoin above its 200-day average {r(a)} | below {r(~a&good)} | above the 50-day {r(up50[k]&good)} | below {r(~up50[k]&good)}")
