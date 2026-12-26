"""The live tracker on gold and silver, fed with the real futures candles since October 2026 as if they were arriving now, at random moments: weekends,
nightly breaks, American holidays, restarts. It must make the same trades as the backtest on the same candles, and never call a closed market blind.
    python test_metals.py          downloads a few months of candles; prints one line per version and market, exit code 0 when all is right"""
import contextlib, io, json, os, tempfile
import numpy as np, pandas as pd
import engine_v2 as V, metals as M, paper_v2 as T
C=["XAUUSDT","XAGUSDT"]; real_now=T.now; ms=lambda s:int(pd.Timestamp(s).timestamp()*1000)
raw={(c,tf):T.download(T.FUTURES,c,tf,s) for c in C for tf,s in (("1h",ms("2025-12-01")),("5m",ms("2026-09-15")))}; print({k:len(v) for k,v in raw.items()})
clock=[ms("2026-10-01T00:07")]; end=real_now()-600_000
T.now=lambda:clock[0]
def dl(source,coin,tf,start):
    assert source==T.FUTURES; a=raw[coin,tf]; return a[(a[:,0]>=start)&(a[:,0]+V.STEP[tf]<=clock[0])]
T.download=dl; T.COINS=C; T.LEDGER=os.path.join(tempfile.mkdtemp(),"l.jsonl"); vs={k:V.VERSIONS[k] for k in ("v2.3","v2.3 steady","s1.5")}; said=[]
rng=np.random.default_rng(1)
def fresh():
    M._hours.clear(); tr=T.Tracker(vs)
    for c in C:
        for tf in T.KEEP: tr.fetch(c,tf)
    tr.restore()
    for v in vs.values():
        for c in C: tr.done.setdefault((v.name,c),int(tr.c[c,v.chart][-1,0]))
    return tr
out=io.StringIO()
with contextlib.redirect_stdout(out):
    tr=fresh(); start=clock[0]; k=0; blind=0
    while clock[0]<end:
        clock[0]+=int(rng.integers(5,56))*60_000; k+=1
        if k%200==0: tr=fresh()
        for c in C:
            for tf in ("1d","4h","1h","5m"):
                if clock[0]>=tr.c[c,tf][-1,0]+2*V.STEP[tf]: tr.fetch(c,tf)
            for v in vs.values(): tr.run(v,c)
            t=clock[0]; idle=t-tr.c[c,"5m"][-1,0]>=3*V.STEP["5m"]; shut=not M.is_open([t-900_000,t]).all(); blind+=idle and not shut
print("steps",k,"| moments that would say NO PRICES although gold trades:",blind)
ev=[json.loads(x) for x in open(T.LEDGER)]; clock[0]=end; M._hours.clear(); bad=0
for name in ("v2.3","v2.3 steady"):
    v=V.VERSIONS[name]
    for c in C:
        arr=lambda tf:(lambda a:dict(t=a[:,0].astype("int64"),o=a[:,1],h=a[:,2],l=a[:,3],c=a[:,4],step=V.STEP[tf]))(T.get(c,tf,ms("2025-12-01")))
        hi={tf:arr(tf) for tf in ("1h","4h","1d")}; ch=hi["1h"]; keep=V.readings; V.readings=lambda q,step,higher=None:keep(q,step,higher or hi); first=int(np.searchsorted(ch["t"],start-V.HOUR,side="right")); bt=V.backtest(v,ch,first=first); V.readings=keep
        live={e["id"].split("|")[2]:e["net_R"] for e in ev if e["ev"]=="close" and e["version"]==name and e["coin"]==c}; want={str(int(t)):round(x,3) for t,x,z in zip(bt.t,bt.net,bt.t_out) if z+V.HOUR<=end}
        same=sum(abs(live.get(a,9)-b)<.002 for a,b in want.items()); bad+=len(want)!=same or len(live)!=len(want); print(name,c,"backtest",len(want),"tracker",len(live),"identical",same)
        for a in set(want)^set(live): print("   only","backtest" if a in want else "tracker",T.ts(int(a)),want.get(a),live.get(a))
        for a in set(want)&set(live):
            if abs(want[a]-live[a])>=.002: print("   other result",T.ts(int(a)),want[a],live[a])
scalps=sum(e.get("version")=="s1.5" and e["ev"]=="signal" for e in ev); print(f"scalps on gold and silver: {scalps} (there must be none)")
raise SystemExit(1 if bad or blind or scalps else 0)
