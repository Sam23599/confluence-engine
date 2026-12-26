"""How much money the main edition ties up, 2018 to 2025, every hour: six coins, gold and silver (2.4) and the eight coins of 2.3.
    python -m experiments.exposure

Position = risk / distance of the first stop, so 0.1% risk with a stop 4% away is a position of 2.5% of the account. "Margin" is what has to
lie at the exchange with 3 times leverage: a third of all open positions plus their open loss."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, lab, engine_v2 as V
from evaluate import MS
E=[c+"USDT" for c in "BTC ETH SOL XRP BNB DOGE ADA LINK".split()]; METALS=["XAUUSD","XAGUSD"]; WHERE=os.path.join(os.environ.get("METALS_OUT",""),"commodities"); H=3_600_000
def job(s):
    v=V.VERSIONS["v2.3"]; b=lab.bars(s,v.chart,WHERE if s in METALS else "open"); t=V.backtest(v,{k:b[k] for k in "tohlc"}|dict(step=b["step"]),first=lab.WARMUP[v.chart],keep_open=True)
    return [(q.t_in//H,q.t_out//H,q.size/(abs(q.ref-q.stop)/q.ref),q.dir,q.ref,q.stop) for q in t.itertuples()], (b["t"]//H,b["c"],s)
def show(name,markets,use=.1):
    print(f"\n{name}"); r=lab.pmap(job,markets,5); lo,hi=MS("2018-06-01")//H,MS("2026-01-01")//H; x=np.zeros((2,hi-lo+1)); pnl=np.zeros(hi-lo+1); n=np.zeros(hi-lo+1); lev=[]
    for tr,(T,C,s) in r:
        px=np.full(hi-lo+1,np.nan); k=(T>=lo)&(T<=hi); px[T[k]-lo]=C[k]; px=pd.Series(px).ffill().to_numpy()
        for a,z,w,d,ref,stop in tr:
            a,z=max(a-lo,0),min(z-lo,hi-lo)
            if z<=a: continue
            val=w*px[a:z]/ref; x[0 if d==1 else 1,a:z]+=val; n[a:z]+=1; pnl[a:z]+=w*(px[a:z]/ref-1)*d; lev.append(w)
    tot=x.sum(0)
    for risk in (.1,.2,.3):
        t=tot*risk; ent=np.array(lev)*risk
        print(f"risk {risk}%: positions together, % of the account: median {np.nanmedian(t):.0f}, 95% {np.nanpercentile(t,95):.0f}, 99% {np.nanpercentile(t,99):.0f}, max {np.nanmax(t):.0f}; one position at entry median {np.median(ent):.1f} max {ent.max():.1f}; open positions median {np.median(n):.0f} max {n.max():.0f}; worst open loss {np.nanmin(pnl)*risk:.1f}%")
    need=tot*use/3-np.minimum(pnl*use,0); print(f"margin at 3x plus open loss, % of the account at {use}%: 95%",round(np.nanpercentile(need,95),1),"99%",round(np.nanpercentile(need,99),1),"max",round(np.nanmax(need),1))
if __name__=="__main__":
    show("six coins, gold and silver",E[:6]+METALS); show("eight coins",E)
    for name,markets,use in (("Bitcoin alone",E[:1],.5),("Bitcoin and Ether",E[:2],.3),("BTC, ETH, SOL",E[:3],.3),("SOL, BNB, XRP",[E[2],E[4],E[3]],.3),("five coins",E[:5],.2),("SOL, BNB, gold",[E[2],E[4],METALS[0]],.3),("BTC, ETH, gold",[*E[:2],METALS[0]],.3)): show(name,markets,use)
