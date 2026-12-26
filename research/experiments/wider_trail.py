"""Would a wider trailing stop serve the main edition better?      python -m experiments.wider_trail      (needs the same data as two_entries.py)

With 12, 16 or 20 ATR instead of 8 the average trade earns more on nearly every set of data, old and new. That alone says little: the winners get larger and the
falls between them too. So every line also shows the deepest fall, the yearly profit for each unit of it, and the Sharpe ratio of the weeks.
Result: on the default account 8 ATR has the best profit for its falls (2.1 against 1.4), on the new data the picture is mixed. It stays at 8."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, lab, engine_v2 as V
from dataclasses import replace
from evaluate import MS, PARTS
from experiments.two_entries import SETS, M, E
H=3_600_000; F=V.VERSIONS["v2.3"]
def ver(k): both,stop,trail=k; return replace(F,name="x",setups=tuple(replace(s,stop=float(stop),trail=float(trail)) for s in F.setups if both or s.key=="B"))
def job(j):
    k,s,where,lo,hi=j; b=lab.bars(s,"1h",where); t=V.backtest(ver(k),{x:b[x] for x in "tohlc"}|dict(step=b["step"]),first=max(lab.WARMUP["1h"],int(np.searchsorted(b["t"],lo))),keep_open=True); T,C=b["t"],b["c"]; n=hi//H-lo//H+1; p=np.zeros(n); o=np.zeros(n)
    if not len(t): return p,0,0,0,0,o
    t=t[t.t<hi]; c=.06 if s.startswith(("XA","WTI","BCO")) else .14; hold=[]; win=0
    for q in t.itertuples():
        a,z=np.searchsorted(T,q.t_in),np.searchsorted(T,q.t_out); f=abs(q.ref-q.stop); x=np.diff(np.r_[0.0,(C[a:z]-q.entry)*q.dir/f,q.gross]); x[0]-=c/(100*f/q.ref); h=np.r_[T[a:z],q.t_out]//H-lo//H; g=(h>=0)&(h<n); np.add.at(p,h[g],q.size*x[g]); o[h[g]]+=1; hold.append((q.t_out-q.t_in)/H); win+=q.gross-c/(100*f/q.ref)>0
    return p,len(t),float(t["size"].sum()),float(np.sum(hold)),win,o
KS=[(1,3,8),(0,3,8),(1,3,12),(0,3,12),(0,3,16),(0,3,20),(0,4,12),(0,4,16)]
if __name__=="__main__":
    G={n:v for n,v in SETS.items()}; C26=os.path.join(M,"commodities-2026-clean")
    G["ACCOUNT 2.4: 6 coins gold silver 2018-26"]=[(c,"all") for c in E[:6]]+[("XAUUSD",C26),("XAGUSD",C26)]
    for n,g in G.items():
        if isinstance(g,list): items,lo,hi=g,MS("2018-01-01"),MS("2026-12-25")
        else: w,cs,lo,hi=g; items=[(c,w) for c in cs]
        print(f"\n{n}")
        for k in KS:
            r=lab.pmap(job,[(k,c,w,lo,hi) for c,w in items],7); x=sum(a[0] for a in r); N=sum(a[1] for a in r); W=sum(a[2] for a in r); e=np.cumsum(x); fall=(np.maximum(np.maximum.accumulate(e),0)-e).max(); wk=np.add.reduceat(x,np.arange(0,len(x),168)); yrs=len(x)/8766
            print(f"   {'B+P' if k[0] else 'B  '} stop {k[1]} trail {k[2]:2d}: {N:5d} trades, won {100*sum(a[4] for a in r)/max(N,1):2.0f}%, hold {sum(a[3] for a in r)/max(N,1)/24:4.1f} d, avg {x.sum()/W:+.2f} R, sum {x.sum():+6.0f}, fall {fall:4.0f}, per fall/yr {x.sum()/fall/yrs:5.2f}, Sharpe {wk.mean()/wk.std()*52**.5:5.2f}"+(" | "+" ".join(f"{y%100}:{v:+.1f}" for y,v in (pd.Series(x,index=pd.to_datetime(np.arange(len(x))*H+lo,unit='ms'))*.1).groupby(lambda i:i.year).sum().items()) if isinstance(g,list) else ""),flush=True)
