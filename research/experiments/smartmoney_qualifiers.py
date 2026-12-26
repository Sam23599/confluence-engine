"""Stage 2: which facts separate good sweep setups (A and D) from bad ones? A fixed list, cut-offs written before looking at
any result (medians of the setups or round numbers). Same exit for all: stop 3 and trail 5 ATRs of the 1h chart.

For every fact: both sides of the split traded one at a time, the difference over ALL signals in 2020-22 and in 2023-24, and
the gain over a placebo that enters the same side 1 to 48 hours later (if waiting is as good, the setup has no timing value).

    python smartmoney_qualifiers.py 15m [name name ...]
"""
import os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smartmoney_table import lab, feats, FEATS, load, view, run
from smartmoney_detail import Y23

FAM = "smartmoney"
OUT = ("fill_i", "exit_i", "gross", "net", "why", "hold_h", "riskpct")


def splits(e):
    """name -> (good side, bad side) as boolean arrays. 'Good' is what the textbooks say."""
    d, h = e.dir, e.hour_utc
    room_h = e.room * e.atr / e.atr_1h
    return {
        "4h trend: with | against": (d * e.tr_4h > .9, d * e.tr_4h < -.9),
        "1d trend: with | against": (d * e.tr_1d > .9, d * e.tr_1d < -.9),
        "7d move: with | against": (d * e.mom_7d > 0, d * e.mom_7d <= 0),
        "BTC 4h trend: with | against": (d * e.btc_tr_4h > .9, d * e.btc_tr_4h < -.9),
        "4h ADX > 25 | below": (e.adx_4h > 25, e.adx_4h <= 25),
        "big level swept | swing only": (e.sweep.isin(["pd", "or", "asia", "lon"]), e.sweep.isin(["h1", "m15"])),
        "sweep deeper than .75 ATR | less": (e.depth > .75, e.depth <= .75),
        "sweep volume > 2x | less": (e.sw_vol > 2, e.sw_vol <= 2),
        "leg from extreme > 2.7 ATR | less": (e.leg > 2.7, e.leg <= 2.7),
        "gap > .34 ATR | less": (e.gap > .34, e.gap <= .34),
        "order block | none (A only)": ((e.trig == "A") & e.ob, (e.trig == "A") & ~e.ob),
        "NY hours 13-20 UTC | other": ((h >= 13) & (h <= 20), (h < 13) | (h > 20)),
        "weekday | weekend": (e.dow < 5, e.dow >= 5),
        "volatility above its 30d median | below": (e.atr_rank > .5, e.atr_rank <= .5),
        "next big level > 1 ATR(1h) away | nearer": (room_h > 1, room_h <= 1),
        "v1 score >= 35 | below": (e.score >= 35, e.score < 35),
    }


def later(job):
    """The placebo: for every signal two entries in the same direction, 1 to 48 hours after it."""
    sym, tf, exit_ = job
    e = load(tf, ["sym", "i", "dir", "trig", "entry_as", "riskATR"])
    e = e[(e.sym == sym) & (e.entry_as == "v1")]
    b, f = lab.bars(sym, tf), feats.load(sym, tf, columns=FEATS)
    h = 3_600_000 // b["step"]
    rng = np.random.default_rng(23 + lab.MAJORS.index(sym))
    r = pd.concat([e.assign(i0=e.i, i=e.i + rng.integers(h, 48 * h + 1, len(e))) for _ in range(2)])
    r = r[r.i < len(b["c"]) - 2]
    i = r.i.to_numpy()
    for k, src in (("atr", "atr"), ("atr_1h", "atr_1h"), ("atr_4h", "atr_4h")):
        r[k] = f[src].to_numpy(float)[i]
    r["ref"], r["sl"] = b["c"][i], b["c"][i] - r.dir * 1e-9
    o = run(b, f, r, exit_)
    return o[["sym", "i0", "dir", "trig", "t", "filled", "why", "net", "gross"]]


def compare(e, exit_, plc, good, bad, name, tf, log=True):
    v = view(e, exit_)
    key = lambda x, i: x.sym.astype(str) + "|" + x[i].astype(str) + "|" + x.dir.astype(str) + "|" + x.trig
    g, b = v[good.to_numpy()], v[bad.to_numpy()]
    if log:
        a, z = name.split(" | ")[0], name
        lab.trial(FAM, f"{tf} {exit_} A+D {a}"[:60], lab.one_at_a_time(g), dict(tf=tf, exit=exit_, split=z, side="good"))
        lab.trial(FAM, f"{tf} {exit_} A+D not: {a}"[:60], lab.one_at_a_time(b), dict(tf=tf, exit=exit_, split=z, side="bad"))
    h = lambda x, k: x[(x.t < Y23) if k == 1 else (x.t >= Y23)]
    pk = key(plc, "i0")
    pg = plc[pk.isin(set(key(g, "i")))]
    r = dict(all=lab.diff(g, b), H1=lab.diff(h(g, 1), h(b, 1)), H2=lab.diff(h(g, 2), h(b, 2)), late=lab.diff(g, pg))
    f = lambda q: f"{q['diff']:+.3f} [{q['lo']:+.3f},{q['hi']:+.3f}] p={q['p_better']:.2f}"
    print(f"      good-bad {f(r['all'])} | 2020-22 {r['H1']['diff']:+.3f} p={r['H1']['p_better']:.2f} | 2023-24 {r['H2']['diff']:+.3f} "
          f"p={r['H2']['p_better']:.2f} || good vs same side later {f(r['late'])}", flush=True)
    return r


if __name__ == "__main__":
    tf = sys.argv[1]
    exit_ = "c3_t5c" if tf == "1h" else "h3_t5h"
    e = load(tf)
    e = e[(e.riskATR >= .4) & (e.riskATR <= 3) & (e.entry_as == "v1")]
    plc = pd.concat(lab.pmap(later, [(s, tf, exit_) for s in lab.MAJORS], 2), ignore_index=True)
    v = view(e, exit_)
    for k in sorted(e.trig.unique()):
        q = lab.diff(v[v.trig == k], plc[plc.trig == k])
        print(f"setup {k}: all signals vs the same side 1-48h later: {q}")
    ad = e[e.trig.isin(["A", "D"])]
    for name, (g, b) in splits(ad).items():
        if len(sys.argv) > 2 and not any(w in name for w in sys.argv[2:]):
            continue
        print("--", name)
        compare(ad, exit_, plc, g, b, name, tf)
