"""Simple rules (at most five readings) against the models, and the slower ideas.

    python experiments/ceiling_rules.py simple|slow|breakout

A rule is a condition for longs; shorts are its exact mirror. Whenever it holds and there is no position, enter at the
next open. Stop 3 ATR, trail 5 ATR from the best price, no target, no time limit, ATR of the chart the signal is read on.
"""
import sys
from ceiling_trades import *

COLS = ["t", "atr", "tr_1h", "tr_4h", "tr_1d", "btc_tr_4h", "btc_tr_1d", "btc_mom_1d", "btc_mom_7d", "mom_1d", "mom_7d", "mom_30d", "rsi2",
        "rngpos_7d", "rngpos_30d", "slope50_4h", "macdh_4h", "d_ema200"]
_c = {}


def data(s, tf):
    if (s, tf) not in _c:
        d = feats.load(s, tf, columns=[k for k in COLS if not (tf == "4h" and k == "tr_1h")])
        for k in ("rngpos_7d", "rngpos_30d"):
            d[k] = 2 * d[k] - 1                                      # -1 at the low of the range, +1 at the high
        d["rsi2"] = d["rsi2"] - 50
        d["rs_7d"] = d["mom_7d"] - d["btc_mom_7d"]
        _c[s, tf] = (lab.bars(s, tf), d)
    return _c[s, tf]


def new_extreme(b, days):
    """+1 / -1 where the close is beyond the highest high / lowest low of the previous `days` days"""
    n = days * 24 * HOUR // b["step"]; c = b["c"]
    return (c > lab.shift(lab.highest(b["h"], n), 1)).astype(int) - (c < lab.shift(lab.lowest(b["l"], n), 1)).astype(int)


def run(name, tf, rule, stop=3.0, x=TRAIL, coins=lab.MAJORS, params=None, quiet=False):
    """rule(v, brk): v(k) = reading k seen from the trade side, brk(days) = new extreme in the trade direction"""
    out = []
    for s in coins:
        b, d = data(s, tf); a, c = d.atr.to_numpy(float), b["c"]
        ok = (b["t"] >= lab.START) & (np.arange(len(c)) >= lab.WARMUP[tf]) & np.isfinite(a)
        side = np.zeros(len(c), int)
        for q in (1, -1):
            side[ok & rule(lambda k: d[k].to_numpy(float) * q, lambda n: new_extreme(b, n) == q)] = q
        i = np.flatnonzero(side); w = side[i]
        out.append(lab.simulate(b, pd.DataFrame(dict(i=i, dir=w, sl=c[i] - w * stop * a[i])), x))
    tr = lab.one_at_a_time(pd.concat(out))
    r = lab.trial("ceiling", f"{tf} {name}", tr, dict(tf=tf, rule=name, stop=stop, trail=x.trail_atr, **(params or {})), quiet=quiet)
    if not quiet:
        print("      ", sides(tr), r.get("by_year"), flush=True)
    return tr


SIMPLE = {
    "coin 4h trend": lambda v, b: v("tr_4h") > .9,
    "+ btc 4h trend": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9),
    "+ btc 1d trend": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9),
    "+ upper half of 30d range": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9) & (v("rngpos_30d") > 0),
    "+ btc 1d move < 0.5": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9) & (v("rngpos_30d") > 0) & (v("btc_mom_1d") < .5),
    "+ btc 1d move < 0": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9) & (v("rngpos_30d") > 0) & (v("btc_mom_1d") < 0),
    "4 trends, rsi2 pullback": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9) & (v("rngpos_30d") > 0) & (v("rsi2") < -30),
    "coin+btc 4h trend, btc 1d move < 0": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_mom_1d") < 0),
    "coin+btc 4h trend, 5d breakout": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & b(5),
    "4 trends, 5d breakout": lambda v, b: (v("tr_4h") > .9) & (v("btc_tr_4h") > .9) & (v("btc_tr_1d") > .9) & b(5),
}
SLOW = {
    "daily trend": lambda v, b: v("tr_1d") > .9,
    "7d momentum > 0.5": lambda v, b: v("mom_7d") > .5,
    "7d momentum > 1": lambda v, b: v("mom_7d") > 1,
    "30d momentum > 0.5": lambda v, b: v("mom_30d") > .5,
    "30d momentum > 1": lambda v, b: v("mom_30d") > 1,
    "4h ema50 slope > 0.3": lambda v, b: v("slope50_4h") > .3,
    "7d and 30d momentum > 0.5": lambda v, b: (v("mom_7d") > .5) & (v("mom_30d") > .5),
    "7d momentum > 0.5, stronger than btc": lambda v, b: (v("mom_7d") > .5) & (v("rs_7d") > .3),
    "7d momentum > 0.5, not stronger than btc": lambda v, b: (v("mom_7d") > .5) & (v("rs_7d") < .3),
}
BREAKOUT = {f"{n}d breakout{f}": (lambda n, g: lambda v, b: b(n) & g(v))(n, g) for n in (3, 5, 10, 20)
            for f, g in (("", lambda v: True), (" with 4h trend", lambda v: v("tr_4h") > .9))}

if __name__ == "__main__":
    kind = sys.argv[1]
    for tf in (("1h",) if kind == "simple" else ("1h", "4h")):
        for nm, f in dict(simple=SIMPLE, slow=SLOW, breakout=BREAKOUT)[kind].items():
            run(nm, tf, f, coins=[s for s in lab.MAJORS if s != "BTCUSDT"] if "than btc" in nm else lab.MAJORS)
