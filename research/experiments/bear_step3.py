"""Bear family, step 3. (a) 5m: does the 200-day average decide whether a big fall is worth buying outside the full uptrend?
(b) 15m: neighbours of the only short that beat random entries, the break of a tight 12-hour range in a downtrend.
(c) 15m: strong rises outside the uptrend kept going in step 1, so they are bought instead of sold."""
from bear_core import *

X = ("U", 1.5, 4)
A = [dict(name=f"fall {k}D/4h, mixed, {s} EMA200", rule="fall200", p=dict(look=4, k=k, side=s, reg="mixed"), dir=1, ex=X, yard=f"random mixed {s}")
     for s in ("above", "below") for k in (1.0, 1.25, 1.5)] \
  + [dict(name=f"fall {k}D/4h, any regime below EMA200", rule="fall200", p=dict(look=4, k=k, side="below"), dir=1, ex=X, yard="random below") for k in (1.5, 2.0)]
REF = [dict(name=f"fall {k}D/4h, any regime above EMA200", rule="fall200", p=dict(look=4, k=k, side="above"), dir=1, ex=X, yard="random above") for k in (1.0, 1.25, 1.5)]
YA = [dict(name=f"random mixed {s}", rule="random200", p=dict(side=s, reg="mixed"), dir=1, ex=X) for s in ("above", "below")] \
   + [dict(name=f"random {s}", rule="random200", p=dict(side=s), dir=1, ex=X) for s in ("above", "below")]
B = [dict(name=f"break of {h}h range <= {w}D short {ex}{t}", rule=r, p=dict(hours=h, tight=w), dir=-1, ex=ex, yard=f"random short down {ex}")
     for h, w, ex, r, t in ((12, .3, "X12", "breakdown", ""), (12, .4, "X24", "breakdown", ""), (8, .3, "X12", "breakdown", ""), (18, .5, "X12", "breakdown", ""),
                            (12, .4, "X12", "breakdown4", " + 4h down"), (12, .4, "X24", "breakdown4", " + 4h down"))]
C = [dict(name=f"rise {k}D/4h bought, {r} {ex}", rule="rise", p=dict(look=4, k=k, reg=r), dir=1, ex=ex, yard=f"random long {r} {ex}")
     for r, k in (("mixed", .8), ("mixed", 1.25), ("down", .8)) for ex in ("X12", "X24")]

if __name__ == "__main__":
    ya = run("yard3", "5m", YA, family="bear-yardstick"); run("ref3", "5m", REF, family="bear-yardstick", yard=ya)
    print("\n#### (a) 200-day average", flush=True); run("s3 ema200", "5m", A, yard=ya)
    y15 = pd.read_pickle(f"{OUT}/yard_15m.pkl")
    print("\n#### (b) range break", flush=True); run("s3 break", "15m", B, yard=y15)
    print("\n#### (c) follow the rise", flush=True); run("s3 follow", "15m", C, yard=y15)
    print("\nvariants", len(A) + len(B) + len(C))
