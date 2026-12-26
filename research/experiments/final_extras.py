"""Three late ideas on all development data: Bitcoin's trend as a filter for the main edition, risk by depth of the fall for the
scalp edition, and results per coin."""
import os, sys
from dataclasses import replace
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import candidates as C, lab, engine_v2 as V
from evaluate import run, PARTS

PART = ("discovery", "valid-time", "valid-coins")


def main_btc(b, btc, frame="4h", need=.3, mode="agree"):
    """Main edition signals kept only when Bitcoin's trend on `frame` points the same way (agree) or at least not against (notagainst)."""
    ev, x, A, leave = C.main_rule(b, btc, short_rules=True)
    if b["sym"] == "BTCUSDT": return ev, x, A, leave
    f3 = lambda q: (np.sign(q["c"] - lab.ema(q["c"], 50)) + np.sign(lab.ema(q["c"], 20) - lab.ema(q["c"], 50)) + np.sign(q["c"] - lab.ema(q["c"], 200))) / 3
    q = C.ind(btc, frame, f3); j = np.clip(np.searchsorted(btc["t"], b["t"], side="right") - 1, 0, len(q) - 1); B = q[j][ev.i]
    k = (B * ev.dir >= need) if mode == "agree" else (B * ev.dir > -.9)
    return ev[k], x, A, leave


def job(j):
    nm, s, part = j; where, _, lo, hi = PARTS[part]; v = V.VERSIONS[nm]; b = lab.bars(s, v.chart, where)
    t = V.backtest(v, {k: b[k] for k in "tohlc"} | dict(step=b["step"]), first=max(lab.WARMUP[v.chart], int(np.searchsorted(b["t"], max(lo, lab.START)))))
    return t[t.t < hi].assign(sym=s, part=part)


if __name__ == "__main__":
    print("Bitcoin filter (main edition, 1h)")
    for nm, kw in (("no filter", None), ("BTC 4h agrees", {}), ("BTC 4h not fully against", dict(mode="notagainst")), ("BTC daily agrees", dict(frame="1d")), ("BTC daily not fully against", dict(frame="1d", mode="notagainst"))):
        o = []
        for p in PART:
            t = run(f"extras {nm}", C.main_rule if kw is None else main_btc, "1h", p, family="final-extras", quiet=True, workers=4, **(dict(short_rules=True) if kw is None else kw)); r = lab.summary(t)
            o.append(f"{r['net']:+.3f} PF {r['pf']:.2f} {r['per_year']:.0f}/yr {r['net'] * r['per_year']:+.1f}R/yr")
        print(f"  {nm:28s}| " + " | ".join(o), flush=True)
    T = {nm: pd.concat([pd.concat(lab.pmap(job, [(nm, s, p) for s in PARTS[p][1]], 4)) for p in PART]) for nm in ("s1.2", "s1.2 hold", "v2.2")}
    print("\nScalp edition by depth of the fall (daily ATRs): average R, trades")
    for nm in ("s1.2", "s1.2 hold"):
        t = T[nm]; g = t.groupby(["part", pd.cut(t.fall, [0, 1, 1.25, 1.6, 2, 3, 99], right=False)], observed=True).net.agg(["mean", "size"]).round(2)
        print(nm); print(g.unstack(0).swaplevel(axis=1).sort_index(axis=1)[list(PART)].to_string())
    print("\nPer coin, all development data: trades, won %, average R, R a year")
    rows = []
    for nm in ("v2.2", "s1.2", "s1.2 hold"):
        for s, g in T[nm].groupby("sym"):
            y = max((g.t.max() - g.t.min()) / 3.156e10, .5); rows.append((s, nm, len(g), round(100 * (g.net > 0).mean()), round(g.net.mean(), 2), round(g.net.sum() / y, 1)))
    d = pd.DataFrame(rows, columns=["coin", "version", "n", "won", "avg", "R_yr"]).pivot(index="coin", columns="version"); print(d.swaplevel(axis=1).sort_index(axis=1).to_string())
