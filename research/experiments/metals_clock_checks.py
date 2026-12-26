"""Checks on the two finalists of metals_clock.py: neighbours of every setting, lateness, costs, single weeks, the same trade at other hours and in other states,
how strong the best of all combinations gets by chance, and a look for prices from the future. These variants were counted when they were first run, so
nothing is written to the registry here.

    python experiments/metals_clock_checks.py          about two minutes"""
from metals_clock import *
from metals_clock_conditions import COND, WIN, moves
from metals_clock_tests import plain

A, B = FINALISTS.values(); BOTH = (("A gold", A), ("B gold + silver", B))


def go(name, f, markets=None, **kw): return M.run(f["fn"], markets=markets or f["markets"], name="  " + name, log=False, **{**f["kw"], **kw})


def neighbours():
    for nm, f in BOTH:
        print(f"\n{nm}: the rule, then its neighbours"); go("as it is", f)
        for m in (540, 570, 630, 660): go(f"in at {m // 60 - 2:02d}:{m % 60:02d} London", f, start=m)
        for m in (960, 990, 1050, 1080): go(f"out at {m // 60 - 2:02d}:{m % 60:02d} London", f, end=m)
        for n in (5, 10, 15, 30, 40, 50): go(f"mean of {n} days", f, cond=f"down{n}" if f is A else (f"down{n}", "yday_up"))
        for x in (.2, .3, .4, .5, .75, 1.0): go(f"stop {x} mean daily ranges", f, stop=x)
        for t, d in (("in 5 min late", dict(start=605)), ("out 5 min early", dict(end=1015)), ("out 5 min late", dict(end=1025)), ("both 5 min late", dict(start=605, end=1025)), ("both 15 min late", dict(start=615, end=1035))): go(t, f, **d)
        go("BUY instead", f, side=1); go("above the mean instead", f, cond="up20" if f is A else ("up20", "yday_up")); go("oil instead", f, markets=OILS); go("gold and silver", f, markets=METALS); go("silver alone", f, markets=["XAGUSD"])
    print("\nafter a DOWN day, both metals, stop as in B"); go("below the mean after a down day", B, cond=("down20", "yday_down"))


def sturdy():
    for nm, f in BOTH:
        t = go(nm, f); w = t.groupby(t.t // M.lab.WEEK).net.sum().sort_values(ascending=False); c = t.sort_values("t").net.cumsum(); y = pd.to_datetime(t.t, unit="ms").dt
        print(f"    costs 0.02% higher {(t.net - .02 / t.risk).mean():+.3f}, 0.04% higher {(t.net - .04 / t.risk).mean():+.3f} | without the best 10 of {len(w)} weeks {(t.net.sum() - w.head(10).sum()) / len(t):+.3f} | halves {t.net[y.year < 2014].mean():+.3f} {t.net[y.year >= 2014].mean():+.3f}"
              f" | stopped out {100 * (t.why == 1).mean():.0f}% | deepest fall {(c.cummax() - c).max():.0f} R of {c.iloc[-1]:.0f} R in total")


def other_hours():
    for nm, c in (("below the 20-day mean", "down20"), ("below it after an up day", ("down20", "yday_up"))):
        print(f"\nseven hours of selling gold and silver {nm}, by start (New York), plain average")
        for a in range(60, 1440, 120): e = a + 420; print(f"  {(17 + a // 60) % 24:02d}:00", plain(METALS, dict(start=a, end=max(e % 1440, 60), side=-1, hold=int(e >= 1440), cond=c)))


def luck(draws=2000, width=700):
    """All registered windows with all conditions, every week with a random sign: how large does the largest t of the whole table get?"""
    F = np.random.default_rng(5).choice([1, -1], (draws, width)); T = []
    for mk, W in WIN.values():
        bars = [ny(M.load(s)) for s in mk]
        for nm, lo, hi, hold, ck in W:
            for c in [None] + COND + list(range(5)) + [(a, x) for a in ("up20", "down20") for x in ("yday_up", "yday_down", "today_up", "today_down")]:
                t = pd.concat([moves(b, lo, hi, hold, ck, **(dict(wd=[c]) if isinstance(c, int) else dict(cond=c))) for b in bars])
                if len(t) >= 200: w = (t.t // M.lab.WEEK).to_numpy() - 2000; T.append((nm, c, np.bincount(w, t.pct, width), np.bincount(w, minlength=width)))
    def tv(S, N, F): m = F @ S / N.sum(); return m / (np.sqrt(((F * S - m[:, None] * N) ** 2).sum(1)) / N.sum())
    real = np.array([tv(S, N, np.ones((1, width)))[0] for *_, S, N in T]); top = np.stack([np.abs(tv(S, N, F)) for *_, S, N in T]).max(0)
    print(f"\n{len(T)} combinations; largest |t| by chance: median {np.median(top):.1f}, 1 in 20 {np.percentile(top, 95):.1f}, 1 in 100 {np.percentile(top, 99):.1f}")
    for k in np.argsort(-np.abs(real))[:6]: print(f"  {T[k][0]:18s}{str(T[k][1]):26s} t {real[k]:+.1f}   a table of chance has one as strong in {100 * np.mean(top >= abs(real[k])):.1f}% of the cases")


def future():
    """Every price from the entry candle on is spoiled: the orders up to there must stay the same."""
    for nm, f in BOTH:
        n = bad = 0
        for s in f["markets"]:
            ev = f["fn"](M.load(s), **f["kw"])
            for i in np.random.default_rng(2).choice(ev.i.to_numpy(), 40, replace=False):
                b = M.load(s); z = np.random.default_rng(int(i)).uniform(.5, 2, len(b["c"]) - i)
                for x in "ohlc": b[x] = b[x].copy(); b[x][i:] *= z
                e = f["fn"](b, **f["kw"]); p, q = ev[ev.i <= i], e[e.i <= i]; n += 1; bad += not (len(p) == len(q) and np.array_equal(p.i, q.i) and np.allclose(p.sl, q.sl))
        print(f"{nm}: {n} cuts, {bad} differences")


if __name__ == "__main__":
    neighbours(); print(); sturdy(); other_hours(); luck(); print(); future()
