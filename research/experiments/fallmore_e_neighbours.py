"""Is the final plan a lucky cell? One setting moved at a time, late entries, then two ways to get more out of it: a second,
independent trade when the fall reaches 1.5 daily ATR, and the same buy below the daily EMA200 when the fall is 1.5 or more.
Plan B is run here with its first target at a quarter of the fall."""
from fallmore_final import *

A200 = "sig & a200==1 & f4>=1"


def show(R, S, names):
    for n in names: s = S[n]; print(f"{n:44s} n={s['n']:5d} {s['a_year']:5.1f}/y win {s['win']:4.1f} net {s['net']:+.3f} [{s['lo']:+.3f},{s['hi']:+.3f}] t{s['t']:+5.1f} | R/y {s['R_year']:+5.1f} | {s['h1']:+.2f} {s['h2']:+.2f} no5 {s['no5']:+.2f} c+{s['coins_pos']} | sharpe {s['sharpe']:.2f} dd {s['dd']:.0f}", flush=True)


if __name__ == "__main__":
    for nm, kw in {"size 0.9": dict(k=.9), "size 1.1": dict(k=1.1), "fall over 3h": dict(look_h=3), "fall over 6h": dict(look_h=6), "out after 3h": dict(hold_h=3), "out after 6h": dict(hold_h=6),
                   "daily EMA 100": dict(ema_d=100), "daily EMA 150": dict(ema_d=150), "entered 5 min late": dict(late=1), "entered 15 min late": dict(late=3)}.items():
        go("plan A " + nm, **(A | kw))
    print()
    deep = dict(share=.5); wide = "sig & ((a200==1 & f4>=1) | (T==0 & f4>=1.5))"
    V = [dict(name="plan A at 1.0", q=A200, **deep), dict(name="plan A at 1.5 alone", q="sig & a200==1 & f4>=1.5", **deep), dict(name="plan A, also neutral market from 1.5", q=wide, **deep)]
    R, S = run("e", V, show=False); show(R, S, [v["name"] for v in V])
    both = pd.concat([R["plan A at 1.0"], R["plan A at 1.5 alone"]], ignore_index=True); s = lab.trial("fallmore", "e plan A, second trade at 1.5", both, dict(levels=[1.0, 1.5]), quiet=True); s.update(facts(both, years("5m")))
    show(None, {"second trade when the fall reaches 1.5": s}, ["second trade when the fall reaches 1.5"])
