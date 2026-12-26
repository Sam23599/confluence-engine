"""looks_main.py for gold, silver and oil, 2009 to 2025, at 0.06% costs: a few looks a day in Indian time, nothing in between but the stop order.
A trade may be joined as long as its market has been open for no more than `age` hours since the signal.      python -m experiments.looks_metals"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, lab, engine_v2 as V
P=os.path.join(os.environ.get("METALS_OUT",""),"commodities"); H,M5,DAY,IST=3_600_000,300_000,86_400_000,19_800_000; COST=.0006
PLANS={"always there":None,"5 looks 08 11:30 15 19 23":(8,11.5,15,19,23),"4 looks 08 13 18 23":(8,13,18,23),"3 looks 08 14 21":(8,14,21),"1 look 21":(21,)}; AGES=(12,24)
def conv(utc):
    """UTC to the clock of the candles (New York + 7 hours)."""
    return (pd.to_datetime(np.asarray(utc),unit="ms",utc=True).tz_convert("America/New_York").tz_localize(None)+pd.Timedelta(hours=7)).astype("datetime64[ms]").astype("int64").to_numpy()
def job(sym):
    b,f=lab.bars(sym,"1h",P),lab.bars(sym,"5m",P); ch={k:b[k] for k in "tohlc"}|dict(step=H); v=V.VERSIONS["v2.3"]; r=V.readings(ch,H); s=V.signals(v,r); T,ft=b["t"],f["t"]; base=V.backtest(v,ch,first=lab.WARMUP["1h"]); out=[]
    grid={p:np.sort(conv([d*DAY-IST+int(h*H) for d in range(int(T[0]//DAY),int(T[-1]//DAY)+40) for h in hs])) for p,hs in PLANS.items() if hs}
    for q in base.itertuples():
        p=V.Position(v.setups[0],q.dir,q.ref,q.stop,q.entry,q.t_in,H); k=q.i+1; when,stops=[int(T[q.i])+H],[q.stop]
        while k<len(T) and not p.why:
            p.on_candle(int(T[k]),b["o"][k],b["h"][k],b["l"][k],b["c"][k],r["a1"][k],s["cover"][k]); k+=1
            if p.leave or p.why: break
            when.append(int(T[k-1])+H); stops.append(p.stop)
        over=int(T[min(k,len(T))-1])+H; when,stops,d=np.array(when),np.array(stops),q.dir
        for plan,hs in PLANS.items():
            for age in AGES:
                if hs is None: out.append((plan,age,True,q.gross-COST*q.entry/abs(q.ref-q.stop),q.size,q.t)); continue
                g=grid[plan]; looks=g[np.searchsorted(g,when[0]):]; e=stop=None; net=0.0
                for x in looks:
                    now=int(np.searchsorted(ft,x+M5))
                    if now>=len(ft): e=None; break
                    if e is not None:
                        lows=(f["l"][last:now]<=stop) if d==1 else (f["h"][last:now]>=stop)
                        if lows.any():
                            z=last+int(np.argmax(lows)); o=f["o"][z]; px=o if (o-stop)*d<0 and z>last else stop; net=((px-e)*d-COST*e)/p.risk; break
                    if x>=over:
                        if e is not None: net=((f["o"][now]-e)*d-COST*e)/p.risk
                        break
                    level=stops[np.searchsorted(when,x,side="right")-1]
                    if e is None:
                        if int(np.searchsorted(T,x))-int(np.searchsorted(T,when[0]))>age: break                    # hours in which the market was open
                        if (f["o"][now]-level)*d<=0: break
                        e,stop,last=f["o"][now],level,now
                    else:
                        if (level-stop)*d>0: stop=level
                        if (f["o"][now]-stop)*d<=0: net=((f["o"][now]-e)*d-COST*e)/p.risk; break
                        last=now
                out.append((plan,age,e is not None,net,q.size,q.t))
    return pd.DataFrame(out,columns=["plan","age","joined","net","w","t"]).assign(sym=sym)
if __name__=="__main__":
    d=pd.concat(lab.pmap(job,["XAUUSD","XAGUSD","WTIUSD","BCOUSD"],4)); d["r"]=d.w*d.net
    for name,x in (("gold and silver",d[d.sym.str.startswith("XA")]),("all four",d)):
        print(name)
        for plan in PLANS:
            g=x[x.plan==plan].groupby("age"); a=g.r.sum()/g.w.sum(); print(f"  {plan:28s}"+"  ".join(f"up to {h} h: {a[h]:+.3f} R ({100*g.joined.mean()[h]:.0f}% joined)" for h in (AGES if PLANS[plan] else AGES[:1])))
