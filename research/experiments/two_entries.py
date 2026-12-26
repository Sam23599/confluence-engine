"""Do both entries of the main edition earn their keep? Breakouts (B) and pullbacks (P) apart, on the data the rules were made on and on all data they had
never seen; then the account at 0.1% risk with both and with breakouts only.      python -m experiments.two_entries

Looked at on 26 December 2026 after every exam was over, so this is a finding, not a test: there is no fresh data left to check it on. 2026 and the ten new
coins need open_lockbox.py, the other new sets get_before_2018.py and get_commodities.py with experiments/commodities.py (clean and 2026 clean)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, lab, scoreboard as S, engine_v2 as V
from evaluate import PARTS, MS
M=os.environ.get("METALS_OUT",""); E=[c+"USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]; H=3_600_000; NAME={"both":"v2.3","B":"v2.3 breakouts"}
SETS={"made on: 2020-24, 10 coins":PARTS["discovery"][:1]+tuple(PARTS["discovery"][1:]),"made on: 2025, 10 coins":PARTS["valid-time"],"made on: 7 other coins 2020-25":PARTS["valid-coins"],"seen late: 2018-19, 8 coins":PARTS["old-years"],
 "NEW: 10 coins, 2020-25":PARTS["lock-older-years"],"NEW: 27 coins, 2026":PARTS["lock-2026"],"NEW: 7 coins, 2013-17":("before-2018",[c+"USD" for c in ("BTC","LTC","ETH","ETC","ZEC","XMR","DSH")],MS("2013-04-01"),MS("2018-01-01")),
 "NEW: gold silver oil 2009-25":(os.path.join(M,"commodities-clean"),["XAUUSD","XAGUSD","WTIUSD","BCOUSD"],MS("2009-01-01"),MS("2026-01-01")),"NEW: gold silver Brent 2026":(os.path.join(M,"commodities-2026-clean"),["XAUUSD","XAGUSD","BCOUSD"],MS("2026-01-01"),MS("2027-01-01"))}
def job(j):
    v,sym,where,lo,hi=j; v=V.VERSIONS[NAME[v]]; b=lab.bars(sym,"1h",where); ch={k:b[k] for k in "tohlc"}|dict(step=b["step"]); first=max(lab.WARMUP["1h"],int(np.searchsorted(b["t"],lo))); t=V.backtest(v,ch,first=first,keep_open=True)
    if not len(t): return t
    t=t[t.t<hi].assign(sym=sym); c=.06 if sym.startswith(("XA","WTI","BCO")) else .14; t["net"]=t.gross-c/(100*(t.ref-t.stop).abs()/t.ref); return t
def stat(t):
    w=t["size"].to_numpy(); k=np.unique(t.t.to_numpy()//lab.WEEK,return_inverse=True)[1]; a,b=np.bincount(k,w*t.net),np.bincount(k,w); m=np.random.default_rng(1).multinomial(len(a),np.full(len(a),1/len(a)),3000); r=(m@a)/np.maximum(m@b,1e-9); return a.sum()/b.sum(),*np.percentile(r,[5,95])
def hours(j):
    """Hourly result of one market in units of the planned risk, and its number of trades."""
    v,s,lo,hi=j; m=s[:2]=="XA"; b=lab.bars(s,"1h",os.path.join(M,"commodities-2026") if m else "all"); t=V.backtest(V.VERSIONS[NAME[v]],{k:b[k] for k in "tohlc"}|dict(step=b["step"]),first=lab.WARMUP["1h"],keep_open=True); T,C=b["t"],b["c"]; p=np.zeros(hi-lo+1)
    for q in t.itertuples():
        a,z=np.searchsorted(T,q.t_in),np.searchsorted(T,q.t_out); f=abs(q.ref-q.stop); x=np.diff(np.r_[0.0,(C[a:z]-q.entry)*q.dir/f,q.gross]); x[0]-=(.06 if m else .14)/(100*f/q.ref); h=np.r_[T[a:z],q.t_out]//H; k=(h>=lo)&(h<=hi); np.add.at(p,h[k]-lo,q.size*x[k])
    return p,int((t.t>=lo*H).sum())


if __name__=="__main__":
    print(f"{'':34s}{'B inside 2.3':>26s}{'P inside 2.3':>28s}{'2.3 (both)':>14s}{'B alone':>22s}   sum of R: both / B alone")
    for n,(where,coins,lo,hi) in SETS.items():
        r={v:pd.concat([x for x in lab.pmap(job,[(v,c,where,lo,hi) for c in coins],5) if len(x)]) for v in ("both","B")}; t,u=r["both"],r["B"]; b,p=t[t.setup=="B"],t[t.setup=="P"]
        f=lambda x:"%+.2f [%+.2f,%+.2f] %4d"%(*stat(x),len(x)); print(f"{n:34s}{f(b):>26s}{f(p):>28s}{stat(t)[0]:+12.2f}  {f(u):>24s}   {(t['size']*t.net).sum():+.0f} / {(u['size']*u.net).sum():+.0f}")
    lo,hi=MS("2018-01-01")//H,MS("2026-12-25")//H; yrs=(hi-lo)/8766; fall=lambda x:(lambda e:float((np.maximum(np.maximum.accumulate(e),0)-e).max()))(np.cumsum(x)); print(f"\naccount at 0.1% risk per trade, 2018 to 2026{'trades a year':>30s}  per year  deepest fall")
    for title,g in (("eight coins (2.3)",E),("six coins, gold and silver (2.4)",E[:6]+["XAUUSD","XAGUSD"])):
        for v in ("both","B"):
            r=lab.pmap(hours,[(v,s,lo,hi) for s in g],5); x=.1*sum(p for p,_ in r); print(f"  {title:34s}{'both entries' if v=='both' else 'breakouts only':16s}{sum(n for _,n in r)/yrs:14.0f}{x.sum()/yrs:15.1f}%{fall(x):13.1f}%")
