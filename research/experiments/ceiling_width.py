"""Is it the 4h signal or the 4h-sized exits? And how much of it is just the market going up?

    python experiments/ceiling_width.py

Part 1: random, always long and always short on 4h candles with the same exits (3 ATR stop, 5 ATR trail).
Part 2: the 5-day breakout with the 4h trend, signal read on 1h or 4h candles, exits sized by the 1h or the 4h ATR, all
        simulated on 1h candles.
Part 3: skill = result of the rule minus the result of entering the same coin on the same side at random moments of
        the same calendar quarter, with the same exits. This takes the drift of the market out.
"""
from ceiling_rules import *


def entries(s, tf, days=5, trend=True):
    """(close time, side) of every candle where the breakout holds, read on `tf` candles"""
    b, d = data(s, tf); e = new_extreme(b, days)
    if trend:
        e = np.where(d["tr_4h"].to_numpy() * e > .9, e, 0)
    ok = (b["t"] >= lab.START) & (np.arange(len(e)) >= lab.WARMUP[tf]) & np.isfinite(d.atr.to_numpy())
    i = np.flatnonzero(ok & (e != 0))
    return b["t"][i] + b["step"], e[i]


def atr_on(s, tf, src):
    """ATR(14) of `src` candles, last closed one, on every `tf` candle"""
    b = lab.bars(s, tf)
    if src == tf:
        return b, lab.atr(b["h"], b["l"], b["c"])
    x = lab.htf(b, src); return b, lab.up(lab.atr(x["h"], x["l"], x["c"]), x["map"])


def trade(s, tf, ct, side, src, stop=3.0, x=TRAIL):
    """enter at the open after close time ct on the `tf` chart, exits sized by the ATR of `src` candles"""
    b, a = atr_on(s, tf, src); i = np.searchsorted(b["t"] + b["step"], ct)
    k = (i < len(b["t"])) & np.isfinite(a[np.minimum(i, len(a) - 1)]); i, side = i[k], side[k]
    return lab.simulate(b, pd.DataFrame(dict(i=i, dir=side, sl=b["c"][i] - side * stop * a[i])), x, a)


def every(s, tf, side):
    b = lab.bars(s, tf); i = np.arange(max(lab.WARMUP[tf], int(np.searchsorted(b["t"], lab.START))), len(b["t"]) - 2)
    return b["t"][i] + b["step"], side(len(i))


def skill(rule, base):
    """per trade: net minus the average net of all-moments entries, same coin, side and calendar quarter"""
    q = lambda t: pd.to_datetime(t.t, unit="ms").dt.to_period("Q").astype(str)
    b = base[base.filled & (base.why != "END")]; m = b.groupby([b.sym, b.dir, q(b)]).net.mean()
    r = rule[rule.filled & (rule.why != "END")].copy()
    r["net"] = r.net.to_numpy() - m.reindex(pd.MultiIndex.from_arrays([r.sym, r.dir, q(r)])).to_numpy()
    return r.dropna(subset=["net"])


if __name__ == "__main__":
    one = lambda v: lab.one_at_a_time(pd.concat(v))
    def show(nm, tr, **p):
        r = lab.trial("ceiling", nm, tr, dict(**p)); print("      ", sides(tr), r["by_year"], flush=True); return tr
    rng = np.random.default_rng(4); ones = lambda n: np.ones(n, int)
    print("--- part 1")
    for nm, f in (("random", lambda n: rng.choice([1, -1], n)), ("always long", ones), ("always short", lambda n: -ones(n))):
        show(f"4h yardstick {nm}", one([trade(s, "4h", *every(s, "4h", f), "4h") for s in lab.MAJORS]), tf="4h", kind=nm)
    print("--- part 2, all on 1h candles"); keep = {}
    for sig in ("1h", "4h"):
        for src in ("1h", "4h"):
            keep[sig, src] = show(f"1h chart, {sig} signal, {src} exits", one([trade(s, "1h", *entries(s, sig), src) for s in lab.MAJORS]), signal=sig, exits=src)
    print("--- part 3")
    for src in ("1h", "4h"):
        base = pd.concat([trade(s, "1h", *every(s, "1h", f), src) for s in lab.MAJORS for f in (ones, lambda n: -ones(n))])
        for sig in ("1h", "4h"):
            k = skill(keep[sig, src], base); a = lab.summary(k); L, S = lab.summary(k[k.dir > 0]), lab.summary(k[k.dir < 0])
            print(f"{sig} signal, {src} exits: beyond random moments {a['net']:+.3f} [{a['lo']:+.3f},{a['hi']:+.3f}] t={a['t']:+.1f}  long {L['net']:+.3f} (t {L['t']:+.1f})  short {S['net']:+.3f} (t {S['t']:+.1f})", a["by_year"], flush=True)
