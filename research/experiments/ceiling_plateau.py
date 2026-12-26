"""Neighbouring settings of the finalists, and the same rules on 15m and 5m charts.   python experiments/ceiling_plateau.py

A  4h candles: 7-day and 30-day move, each larger than 0.5 (move / (ATR x sqrt(candles))), same direction. 4h exits.
B  4h candles: close beyond the 5-day high/low with the coin's 4h trend. 4h exits.
C  1h candles: 4h trend of the coin and of Bitcoin agree, Bitcoin's last 24 hours went the other way. 1h exits.
Exits are always: stop k x ATR, trail m x ATR from the best price since entry, no target, no time limit.
"""
from ceiling_width import *


def momentum(s, tf, days, lim):
    """side of every candle where all moves over `days` are larger than `lim` in the same direction"""
    b, d = data(s, tf); c, a = b["c"], d.atr.to_numpy(float); up = dn = (b["t"] >= lab.START) & (np.arange(len(c)) >= lab.WARMUP[tf]) & np.isfinite(a)
    for n in days:
        k = n * 24 * HOUR // b["step"]; m = (c - lab.shift(c, k)) / (a * np.sqrt(k)); up, dn = up & (m > lim), dn & (m < -lim)
    i = np.flatnonzero(up | dn); return b["t"][i] + b["step"], np.where(up[i], 1, -1)


def pullback(s, lim=0.0, btc_trend=True, daily=False):
    b, d = data(s, "1h"); side = np.zeros(len(d), int); ok = (b["t"] >= lab.START) & (np.arange(len(d)) >= lab.WARMUP["1h"]) & np.isfinite(d.atr.to_numpy())
    for q in (1, -1):
        g = (d.tr_4h * q > .9) & (d.btc_mom_1d * q < lim) & ((d.btc_tr_4h * q > .9) | (not btc_trend)) & ((d.btc_tr_1d * q > .9) | (not daily))
        side[ok & g.to_numpy()] = q
    i = np.flatnonzero(side); return b["t"][i] + b["step"], side[i]


def trails(m): return lab.Exits(tp1R=0, tp2R=0, max_bars=0, trailR=0, trail_atr=m)


def go(name, ent, tf="1h", src="4h", stop=3.0, trail=5.0):
    tr = lab.one_at_a_time(pd.concat([trade(s, tf, *ent(s), src, stop, trails(trail)) for s in lab.MAJORS]))
    r = lab.trial("ceiling", name, tr, dict(chart=tf, exits=src, stop=stop, trail=trail), quiet=True); t = tr[tr.filled & (tr.why != "END")]; y = pd.to_datetime(t.t, unit="ms").dt.year
    print(f"{name:52s} n={r['n']:5d} {r['per_year']:4.0f}/yr win {r['win']:.0f}% net {r['net']:+.3f} t {r['t']:+.1f} PF {r['pf']:.2f} coins {r['coins_pos']}/10 long {t.net[t.dir > 0].mean():+.2f} "
          f"short {t.net[t.dir < 0].mean():+.2f} 20-22 {t.net[y <= 2022].mean():+.2f} 23-24 {t.net[y >= 2023].mean():+.2f} stop {100 * t.riskpct.median():.1f}% cost {r['cost']:.3f}R {list(r['by_year'].values())}", flush=True)
    return tr


if __name__ == "__main__":
    A = lambda days=(7, 30), lim=.5: (lambda s: momentum(s, "4h", days, lim)); B = lambda s: entries(s, "4h", 5, True); C = lambda **k: (lambda s: pullback(s, **k))
    print("A: settings"); go("A 7d+30d > 0.5", A())
    for days, lim in (((7, 30), .25), ((7, 30), .75), ((5, 20), .5), ((10, 30), .5), ((14, 30), .5), ((7, 14), .5), ((10, 60), .5)):
        go(f"A {'+'.join(map(str, days))}d > {lim}", A(days, lim))
    for nm, f, src, grid in (("A 7d+30d", A(), "4h", ((2, 5), (4, 5), (3, 3), (3, 7), (3, 10))), ("B 5d breakout", B, "4h", ((2, 5), (4, 5), (3, 3), (3, 7), (3, 10))),
                             ("C pullback", C(), "1h", ((2, 5), (4, 5), (3, 3), (3, 7), (3, 10)))):
        print(nm, "exits")
        for k, m in grid:
            go(f"{nm} stop {k} trail {m}", f, src=src, stop=float(k), trail=float(m))
    print("C: settings")
    for nm, k in (("btc 1d < 0.25", dict(lim=.25)), ("btc 1d < -0.25", dict(lim=-.25)), ("no btc trend", dict(btc_trend=False))):
        go("C " + nm, C(**k), src="1h")
    print("other charts")
    for tf in ("15m", "5m"):
        go(f"A on the {tf} chart", A(), tf=tf); go(f"B on the {tf} chart", B, tf=tf); go(f"C on the {tf} chart", C(), tf=tf, src="1h")
