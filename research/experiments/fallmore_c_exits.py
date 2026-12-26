"""Part (c): exits for the base entry (5m, strict daily uptrend, 4h fall of at least 1.0 daily ATR). Every plan is shown next to random
buys in the same uptrend with the same exits, because a near target or a wide stop lifts the win rate of any entry."""
from fallmore_core import *

BASE = "sig & T==1 & f4>=1"; YARD = "rnd & T==1"


def plans():
    P = {f"hold {h}h": dict(hold=h) for h in (.5, 1, 2, 3, 6, 8, 12, 24)}
    P |= {f"stop {s}": dict(stop=s) for s in (1, 2, 2.5, 3.5)}
    P |= {"stop 1 hold 2h": dict(stop=1, hold=2), "stop 2.5 hold 8h": dict(stop=2.5, hold=8), "stop 2.5 hold 12h": dict(stop=2.5, hold=12)}
    P |= {f"stop {x}U under the 4h low": dict(low=x) for x in (.25, .5, 1.0)}
    P |= {f"target {x} of the fall": dict(share=x) for x in (.25, .38, .5, .75, 1.0)}
    P |= {f"target {x} of the fall, 12h": dict(share=x, hold=12) for x in (.5, 1.0)}
    P |= {f"target {x}R": dict(tp=x) for x in (.5, .75, 1, 1.5, 2)}
    P |= {f"half off at {x}R": dict(tp1=x, f1=.5) for x in (.5, .75, 1)}
    P |= {"half off at .75R, then stop to entry": dict(tp1=.75, f1=.5, be=.75), "stop to entry after 1R": dict(be=1.0)}
    P |= {f"leave at {x}": dict(leave=x) for x in ("rsi50", "rsi60", "rsi70", "ema50")}
    P |= {f"second half {x}U lower": dict(q2=.5, at=x) for x in (.5, .75, 1.0)}
    return P


def compare(tag, P, q=BASE, yard=YARD, ref=None, tf="5m"):
    V = [dict(name=f"{tag} {k}", q=q, tf=tf, **p) for k, p in P.items()]
    Y = [dict(v, q=yard) for v in V if "share" not in v]
    A, S = run("c", V, show=False); B, SY = run("c yard", Y, family="fallmore-yardstick", show=False)
    for v in V:
        n = v["name"]; s = S[n]; g = lab.diff(A[n], B[n]) if n in B else None
        print(f"{n:52s} {s['a_year']:5.1f}/y win {s['win']:4.1f} net {s['net']:+.3f} t{s['t']:+5.1f} pf {s['pf']:4.2f} | R/y {s['R_year']:+5.1f} pct {s['pct']:+.2f} sl {s['sl']:2.0f}% | {s['h1']:+.2f} {s['h2']:+.2f} no5 {s['no5']:+.2f} c+{s['coins_pos']}"
              + (f" | random win {SY[n]['win']:4.1f} net {SY[n]['net']:+.3f}, gap {g['diff']:+.3f} [{g['lo']:+.2f},{g['hi']:+.2f}]" if g else ""), flush=True)
    return A, S, SY


if __name__ == "__main__":
    compare("base:", {"stop 1.5 hold 4h": {}} | plans())
