"""Bear family, step 4: closing check on short scalps. One central version of each short idea at the two ends of the holding range that
step 1 left out (1 hour on 5m, 24 hours on 15m), then a count over every short variant this family has tried."""
import json
from bear_core import *

IDEA = {"rebound, 50% won back": ("rebound", dict(frac=.5)), "stalled rise 1D/24h, close < 15m EMA20": ("stall", dict(look=24, k=1.0, tf="15m")),
        "failed rally at 1h EMA50": ("failed", dict(tf="1h", ema=50)), "break of 12h range <= 0.3D": ("breakdown", dict(hours=12, tight=.3))}


def table():
    """All shorts in the registry of this family: how many made money after costs, and how the best compares with luck."""
    r = [json.loads(q) for q in open(lab.REGISTRY)]
    s = [q for q in r if q["family"] == "bear" and q["params"].get("dir") == -1 and q["result"].get("n", 0) >= 30]
    d = pd.DataFrame([dict(name=q["name"], **{k: q["result"][k] for k in ("n", "gross", "net", "t")}) for q in s]).drop_duplicates("name", keep="last")
    print(f"\n{len(d)} short variants: {(d.net > 0).sum()} positive after costs, {(d.gross > 0).sum()} before costs; mean gross {d.gross.mean():+.3f}, mean net {d.net.mean():+.3f}; "
          f"best t {d.t.max():+.1f}, median t {d.t.median():+.1f}")
    print(d.sort_values("net", ascending=False).head(8).to_string(index=False))


if __name__ == "__main__":
    if "table" not in sys.argv:
        y5 = run("yard4", "5m", [dict(name="random short down 1h", rule="random", p=dict(reg="down"), dir=-1, ex=("U", 1.5, 1))], family="bear-yardstick")
        y15 = pd.read_pickle(f"{OUT}/yard_15m.pkl")
        run("s4", "5m", [dict(name=f"{k}, short 1h", rule=r, p=p, dir=-1, ex=("U", 1.5, 1), yard="random short down 1h") for k, (r, p) in IDEA.items()], yard=y5)
        run("s4", "15m", [dict(name=f"{k}, short X24", rule=r, p=p, dir=-1, ex="X24", yard="random short down X24") for k, (r, p) in IDEA.items()], yard=y15)
    table()
