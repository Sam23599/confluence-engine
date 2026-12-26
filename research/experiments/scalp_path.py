"""What did the price do after the scalp's signals, year by year? Average move from the signal, in units of the stop distance, without stops and costs, 5 minutes to 72 hours
later. Same coins and years as scalp_by_turnover.py, which has to run first.      python -m experiments.scalp_path

Result: from 2019 to 2025 the price was higher after 5 minutes, an hour, four hours and a day in every year (each week counted once). In 2026 it was not higher at any of these
times. So no other exit would have saved the scalp: the bounce itself was missing."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from experiments.scalp_by_turnover import *
HZ=[1/12,.25,.5,1,2,4,8,12,24,48,72]
def path(j):
    s,y,place=j; f=os.path.join(DIR,f"{s}_{y}.npz")
    if not os.path.exists(f): return pd.DataFrame()
    t=job((s,y,place,"s1.5"))
    if not len(t): return t
    z=np.load(f); T,C,L=z["t"],z["c"],z["l"]; i=np.searchsorted(T,t.t.to_numpy()); out={}
    for h in HZ:
        k=np.minimum(i+int(round(h*12)),len(C)-1); out[f"{h:g}h"]=(C[k]-t.ref.to_numpy())/(t.ref-t.stop).to_numpy()
    k=np.array([L[a+1:min(a+577,len(L))].min() if a+2<len(L) else np.nan for a in i]); out["low48"]=(k-t.ref.to_numpy())/(t.ref-t.stop).to_numpy()
    return t.assign(**out)
if __name__=="__main__":
    U={y:c[:TOP] for y,c in universe().items()}; t=pd.concat([x for x in lab.pmap(path,[(s,y,i+1) for y,c in U.items() for i,s in enumerate(c)],7) if len(x)],ignore_index=True); cols=[f"{h:g}h" for h in HZ]
    print("average move of the price after the signal, in units of the stop distance (no stops, no costs)"); g=t.groupby("year"); a=g[cols].mean().round(2); a["n"]=g.size(); a["lowest in 48 h"]=g.low48.median().round(1); print(a.to_string())
    wk=lambda x:x.groupby([x.year,x.t//lab.WEEK])[cols].mean().groupby("year").mean().round(2); print("\nevery week counted once"); print(wk(t).to_string())
