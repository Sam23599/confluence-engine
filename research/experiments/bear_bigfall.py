"""Bear family, step 2 (5m): the fast-fall buy outside the daily uptrend, mixed and down markets kept apart. Size of the fall, window of
the fall, hold, stop, late entry, one trade per fall, and Bitcoin's own regime. The uptrend rows are for reference only."""
from bear_core import *


def v(name, reg, k=1.25, look=4, ex=("U", 1.5, 4), rule="fall", **o):
    q = dict(name=f"{reg:5s} {name}", rule=rule, p=dict(look=look, k=k, reg=reg, **o.pop("p", {})), dir=1, ex=ex, yard=f"random {reg} {ex}"); q.update(o); return q


BASE = dict(mixed=1.25, down=1.5)                       # size of the fall used for the other neighbourhoods
SIZE = [v(f"k{k} 4h", r, k) for r in ("mixed", "down") for k in (1.0, 1.25, 1.5, 2.0)]
LOOK = [v(f"k{k} {h}h", r, k, h) for r in ("mixed", "down") for h, k in (((1, .9), (2, 1.05), (8, 1.5), (24, 2.0)) if r == "mixed" else ((1, 1.05), (2, 1.25), (8, 1.8), (24, 2.4)))]
HOLD = [v(f"k{BASE[r]} 4h hold{h} stop{s}", r, BASE[r], ex=("U", s, h)) for r in BASE for s, h in ((1.5, 2), (1.5, 8), (1.5, 24), (1.0, 4), (2.5, 4), (2.5, 12))]
ENTRY = [v(f"k{BASE[r]} 4h, {n} candles late", r, BASE[r], late=n) for r in BASE for n in (1, 3)] \
      + [v(f"k{BASE[r]} 4h, first candle of the fall only", r, BASE[r], rule="fall_first") for r in BASE] \
      + [v(f"k{BASE[r]} 4h, Bitcoin {q}", r, BASE[r], rule="fall_btc", p=dict(btc=q)) for r in BASE for q in ("up", "notup")]

if __name__ == "__main__":
    V = SIZE + LOOK + HOLD + ENTRY
    f = f"{OUT}/yard2_5m.pkl"
    if os.path.exists(f): yard = pd.read_pickle(f)
    else:
        ex = sorted({(r["p"]["reg"], r["ex"]) for r in V}, key=str)
        yard = run("yard2", "5m", [dict(name=f"random {r} {e}", rule="random", p=dict(reg=r), dir=1, ex=e) for r, e in ex], family="bear-yardstick", show=False)
        run("ref", "5m", [v(f"k{k} 4h", "up", k) for k in (1.0, 1.25, 1.5, 2.0)], family="bear-yardstick")
    for nm, g in (("size", SIZE), ("look", LOOK), ("hold", HOLD), ("entry", ENTRY)):
        print(f"\n#### {nm}", flush=True); run(f"s2 {nm}", "5m", g, yard=yard)
    print("\nvariants", len(V))
