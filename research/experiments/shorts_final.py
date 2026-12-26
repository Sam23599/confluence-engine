"""Shorts study, part 9: the final form of the short side, tested. Discovery data, 1h (and 15m for the rules that allow it).

    python shorts_final.py

Shorts of a rule are taken only when the coin's own daily trend is not up, and are also closed at the next open once the close
is 1.5 daily ATRs below the close four hours before (1.25 to 2.0 all helped, so the middle is used).
1. Each rule against random shorts under the same daily condition and with the same exits, and against its own signals slid
   in time (200 slides, all coins together, wrapped inside 2020-2024, so clustering stays and only the timing is lost).
2. Longs and shorts together, one position per coin: old short side against the new one, shorts at full and half size.
3. The same short side on 15m candles.
"""
from shorts_core import *
from shorts_exits import FALL
from shorts_yardstick import pooled

NOTUP = lambda R: np.isfinite(R["d"]) & (R["d"] < 1)
COVER = FALL(1.5)


def slides(B, n, sig, n_slides=200, seed=21, **x):
    """average net R of the slid versions, and the share of them at least as good as the real one"""
    rng, H1, out = np.random.default_rng(seed), 3_600_000, []
    real = closed(B.run(sig, n, "short", **x)).net.mean()
    for off in rng.integers(60 * 24, (T1 - T0) // H1 - 60 * 24, n_slides) * H1:
        z = {}
        for s, ev in sig.items():
            b, R = B.B[s], B.R[s]; t = T0 + (b["t"][ev.i.to_numpy()] - T0 + off) % (T1 - T0)
            i = np.unique(np.searchsorted(b["t"], t)); i = i[i < len(b["t"]) - 2]
            z[s] = pd.DataFrame(dict(i=i[R["ok"][i] & np.isfinite(R["A1"][i])], dir=-1))
        out.append(closed(B.run(z, n, "short", **x)).net.mean())
    return real, float(np.mean(out)), float(np.mean(np.array(out) >= real))


def together(B, n, filt, cover, w):
    """Both sides of a rule on one account, one position per coin; shorts count w. Returns the trades with net scaled."""
    out = []
    for s, b in B.B.items():
        R = B.R[s]; L, X, A, *lv = B.S[n, "long"][s]; S = B.S[n, "short"][s][0]
        ok = R["ok"]; k = ok if filt is None else ok & filt(R)
        ev = pd.concat([L[ok[L.i.to_numpy()]], S[k[S.i.to_numpy()]]]).sort_values("i", kind="stable")
        leave = lv[0].copy() if lv else np.zeros(len(b["c"]), np.int8)
        if cover is not None: m = cover(R); leave[m] = np.where(leave[m] == 1, 2, np.where(leave[m] == 2, 2, -1))
        out.append(lab.simulate(b, ev, X, A, leave))
    t = lab.one_at_a_time(pd.concat(out, ignore_index=True)).copy(); k = np.where(t.dir == -1, w, 1.0); t["net"] *= k; t["gross"] *= k
    return t


if __name__ == "__main__":
    B = Bench(); print("1. SHORT SIDE, final form")
    for n in RULES:
        sig = B.signals(n, "short", NOTUP); t = B.run(sig, n, "short", cover=COVER)
        show(f"short {n}, final", t, dict(rule=n, cover=1.5, only_if="own daily not up"))
        r = pooled(B, NOTUP, n, seeds=10, cover=COVER); q = lab.diff(t, r); real, sl, p = slides(B, n, sig, cover=COVER)
        print(f"      minus random shorts, same daily condition and exits ({closed(r).net.mean():+.3f}): {q['diff']:+.3f} [{q['lo']:+.2f},{q['hi']:+.2f}] chance {q['p_better']:.2f}   "
              f"| slid in time {sl:+.3f}, gap {real - sl:+.3f}, slides at least as good {100 * p:.1f}%")
        print("      by coin " + " ".join(f"{s[:-4]} {v:+.2f}" for s, v in closed(t).groupby("sym").net.mean().items()), flush=True)
    print("\n2. BOTH SIDES, one position per coin; net R per trade of the account (shorts scaled by their size)")
    for n in RULES:
        for nm, f, c, w in (("old shorts, full size", None, None, 1.0), ("final shorts, full size", NOTUP, COVER, 1.0), ("final shorts, half size", NOTUP, COVER, .5)):
            t = together(B, n, f, c, w); a = closed(t); y = pd.to_datetime(a.t, unit="ms").dt.year
            if nm.startswith("final") and w == 1: lab.trial(FAMILY, f"{n}, longs and final shorts", t, dict(rule=n, cover=1.5, only_if="own daily not up"), quiet=True)
            print(f"  {n:9s} {nm:24s} n={len(a):5d} net={a.net.mean():+.3f}  total by year " + " ".join(f"{v:+6.0f}" for v in a.groupby(y).net.sum()) +
                  f"  long {a[a.dir == 1].net.mean():+.3f} ({(a.dir == 1).sum()}) short {a[a.dir == -1].net.mean():+.3f} ({(a.dir == -1).sum()})", flush=True)
    del B
    print("\n3. 15m candles"); B = Bench("15m", rules={k: RULES[k] for k in ("breakout", "pullback", "score")})
    for n in ("breakout", "pullback", "score"):
        show(f"15m short {n}, final", B.run(B.signals(n, "short", NOTUP), n, "short", cover=COVER), dict(rule=n, tf="15m", cover=1.5, only_if="own daily not up"))
