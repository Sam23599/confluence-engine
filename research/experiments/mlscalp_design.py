"""Design stage, 2020-2022 only: which score beats the plain 4-hour fall at the same number of trades?

    python experiments/mlscalp_design.py falls|gates|extras

Everything: 5m chart, buy at the next open, stop 1.5 U, out after 4 hours. "vs plain" = result minus the plain fast fall with as many
trades, with the 90% range from resampling weeks for both together. 2023-2024 is not printed here on purpose.
"""
import sys
from mlscalp_fast import *

Y = (2020, 2022)
S0 = lambda d: F(d, "4h")
RW = lambda d, a=1.0, b=1.0, g=1.0: g * F(d, "4h") + a * F(d, "1h") + b * F(d, "15m")               # fall that counts the last hour and last 15 minutes extra
lv = lambda x: np.log2(np.clip(np.nan_to_num(x, nan=1.0), .25, 16))
n0 = lambda x: np.nan_to_num(x)

FALLS = {"fall 4h (plain)": S0, "fall 2h": lambda d: F(d, "2h"), "fall 1h": lambda d: F(d, "1h"), "4h + 1h": lambda d: RW(d, 1, 0), "4h + 1h + 15m": RW, "4h + 1h + 2x15m": lambda d: RW(d, 1, 2),
         "4h + 2x1h + 2x15m": lambda d: RW(d, 2, 2), "1h + 15m": lambda d: RW(d, 1, 1, 0), "4h + 24h/2": lambda d: S0(d) + .5 * F(d, "24h"), "below 1h average": lambda d: n0(d["st1"]), "below 2h average": lambda d: n0(d["st2"]),
         "below 4h average": lambda d: n0(d["st4"]), "below 8h average": lambda d: n0(d["st8"])}
GATES = {}
for g in (.25, .5, 1.0): GATES[f"plain, soft trend {g}"] = (lambda d, g=g: S0(d) + g * n0(d["tr_1d"]), ANY); GATES[f"4h+1h+15m, soft trend {2 * g}"] = (lambda d, g=g: RW(d) + 2 * g * n0(d["tr_1d"]), ANY)
GATES["plain, any trend"] = (S0, ANY); GATES["4h+1h+15m, any trend"] = (RW, ANY)
GATES["4h+1h+15m, coin or btc up"] = (RW, lambda d: UP(d) | (d["btc_tr_1d"] > .9)); GATES["4h+1h+15m, coin and btc up"] = (RW, lambda d: UP(d) & (d["btc_tr_1d"] > .9)); GATES["4h+1h+15m, btc up"] = (RW, lambda d: d["btc_tr_1d"] > .9)
EXTRAS = {"+ volume 15m x.1": lambda d: RW(d) + .1 * lv(d["vol_15m"]), "+ volume 15m x.25": lambda d: RW(d) + .25 * lv(d["vol_15m"]), "+ btc trend x.25": lambda d: RW(d) + .25 * n0(d["btc_tr_1d"]),
          "+ btc 1h fall x1": lambda d: RW(d) - 1.0 * n0(d["btc_1h"]), "- btc 1h fall x1": lambda d: RW(d) + 1.0 * n0(d["btc_1h"]), "+ volatility up x1": lambda d: RW(d) + 1.0 * n0(d["d_rel"]),
          "+ volume, btc trend, volatility": lambda d: RW(d) + .1 * lv(d["vol_15m"]) + .25 * n0(d["btc_tr_1d"]) + .5 * n0(d["d_rel"])}


def show(T, name, score, gate, k, ref, n, base=None):
    m = T.match(score, gate, n, *Y); tr = T.trades(lambda d: gate(d) & (score(d) >= m), *Y)
    s = lab.trial("mlscalp", f"{T.tf} design 2020-22 {name} n~{n}", tr, dict(threshold=round(m, 3), stop=1.5, hold=T.hold, matched_to=k), quiet=True); e = lab.summary(tr, "edge", boot=0); q = lab.diff(tr, ref)
    print(f"  {name:34s} thr {m:5.2f} n {s['n']:5d} win {s['win']:4.1f} net {s['net']:+.3f} t {s['t']:+.1f} edge {e['net']:+.3f} | vs plain {q['diff']:+.3f} [{q['lo']:+.2f},{q['hi']:+.2f}] p {q['p_better']:.2f}", flush=True)
    return tr


if __name__ == "__main__":
    kind = sys.argv[1]; T = Table("5m"); J = {"falls": {k: (f, UP) for k, f in FALLS.items()}, "gates": GATES, "extras": {k: (f, UP) for k, f in EXTRAS.items()}}[kind]
    for k in ((1.0,) if kind != "falls" else (1.0, .8)):
        n = T.count(lambda d: UP(d) & (S0(d) >= k), *Y); ref = T.trades(lambda d: UP(d) & (S0(d) >= k), *Y); print(f"\nsame number of trades as the plain rule at {k} ({n} in 2020-22, net {ref.net.mean():+.3f})")
        for name, (f, g) in J.items(): show(T, name, f, g, k, ref, n)
