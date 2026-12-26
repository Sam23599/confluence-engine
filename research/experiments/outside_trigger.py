"""Question 3 and the last part of question 4: the readings as triggers.
    python -m experiments.outside_trigger hours [readings]     the next 4 and 24 hours explained by a reading, with and without past price moves
    python -m experiments.outside_trigger premium [hours ...]  with or against the premium at its 30-day extremes (further words: 4, 24, own, market, corrected)
    python -m experiments.outside_trigger down                 full daily downtrend only: premium extremes, and DVOL at its 30-day high or low

    python -m experiments.outside_trigger more                 follow-ups: neighbours, premium and price together, DVOL extremes in every trend, the hourly version

premium: at a 5-minute close with rank <= q or >= 1 - q. `with` buys the high premium and shorts the low one, `against` does the opposite. 4 hours with a stop of 1.5 x 1h ATR, 24 hours with 3.
Yardsticks on the same rows: random entries with the rule's own mix of sides; price alone = close at its 30-day extremes, with as many trades, traded in the direction (with the move or against
it) that the rule itself mostly takes."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O, outside_core as X
from experiments.oi_crowd import cut, fit

BACK = {"15m": 3, "1h": 12, "4h": 48, "1d": 288, "3d": 864, "7d": 2016, "30d": 8640}; STOP = {4: 1.5, 12: 3.0, 24: 3.0, 48: 3.0}; ALL = (1, 0, -1)


def _hours(j):
    sym, part, reads = j; k = X.coin(sym, part); b = k["b"]; c, D = b["c"], k["D"]; hh, ll = lab.highest(b["h"], 8640), lab.lowest(b["l"], 8640); place = (c - ll) / (hh - ll)
    i = np.flatnonzero(k["live"] & np.isfinite(place) & ((b["t"] + X.GRID) % X.HOUR == 0)); i = i[i + 288 < len(c)]
    return pd.DataFrame(dict(sym=sym, t=b["t"][i], T=k["T"][i], place=place[i], hot=np.minimum(k["atrpct"][i], 5), f4=(c[i + 48] - c[i]) / D[i], f24=(c[i + 288] - c[i]) / D[i]) | {"m" + n + "_": np.clip((c[i] - lab.shift(c, h)[i]) / D[i], -12, 12) for n, h in BACK.items()} | {r: k[r][i] for r in reads})


def hours(reads, part="discovery"): return pd.concat(lab.pmap(_hours, [(s, part, tuple(reads)) for s in PARTS[part][1]], 5), ignore_index=True)


def _signal(j):
    sym, part, col, q, sign, hold, trends = j; k = X.coin(sym, part); r = k[col]; i = np.flatnonzero(k["live"] & np.isfinite(r) & ((r <= q) | (r >= 1 - q)) & np.isin(k["T"], trends))
    return O.take(k, i, np.where(r[i] >= .5, 1, -1) * sign, stop=STOP[hold], hold_h=hold, keep=["T", "prank", col])


def signals(col, q, sign, hold, part="discovery", trends=ALL):
    d = pd.concat(lab.pmap(_signal, [(s, part, col, q, sign, hold, trends) for s in PARTS[part][1]], 5), ignore_index=True); return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _price(j):
    sym, part, need, sign, hold, trends, least = j; k = X.coin(sym, part); s = 2 * k["prank"] - 1; k["x"] = np.abs(s); i = np.flatnonzero(k["live"] & np.isfinite(k[need]) & (k["x"] >= least) & np.isin(k["T"], trends))
    return O.take(k, i, np.where(s[i] > 0, 1, -1) * sign, stop=STOP[hold], hold_h=hold, keep=["T", "x"])


def price(need, sign, hold, part="discovery", trends=ALL, least=.8):
    d = pd.concat(lab.pmap(_price, [(s, part, need, sign, hold, trends, least) for s in PARTS[part][1]], 5), ignore_index=True); return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _both(j):
    sym, part, col, hold, trends, least = j; k = X.coin(sym, part); s = k[col] + k["prank"] - 1; k["x"] = np.abs(s); i = np.flatnonzero(k["live"] & np.isfinite(s) & (k["x"] >= least) & np.isin(k["T"], trends))
    return O.take(k, i, np.where(s[i] > 0, 1, -1), stop=STOP[hold], hold_h=hold, keep=["T", "x", "prank", col])


def both(col, hold, part="discovery", trends=ALL, least=.6):
    """Premium and price together: s = rank of the premium + rank of the close - 1, both over 30 days, so +1 = both at their high. Trade in the direction of s when its size passes a level."""
    d = pd.concat(lab.pmap(_both, [(s, part, col, hold, trends, least) for s in PARTS[part][1]], 5), ignore_index=True); return d.sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def _hourly(j):
    """The premium's level read at full hours only and ranked among its last 720 hourly values; signals at hour closes only."""
    sym, part, q, sign, hold = j; k = X.coin(sym, part); b = k["b"]; close = b["t"] + X.GRID; full = np.flatnonzero(close % X.HOUR == 0); s = pd.Series(k["mlev"][full], close[full]); grid = np.arange(close[full][0], close[full][-1] + 1, X.HOUR)
    r = s.reindex(grid).rolling(720, min_periods=240).rank(pct=True).reindex(close[full]).to_numpy(); a = np.full(len(close), np.nan); a[full] = r; k["mr"] = a
    i = np.flatnonzero(k["live"] & np.isfinite(a) & ((a <= q) | (a >= 1 - q))); return O.take(k, i, np.where(a[i] >= .5, 1, -1) * sign, stop=STOP[hold], hold_h=hold, keep=["T", "prank", "mr"])


_memo = {}
def once(key, make):
    if key not in _memo: _memo[key] = make()
    return _memo[key]


def judge(name, t, col, hold, fam, part="discovery", trends=ALL, **p):
    """Log a trigger rule next to random entries and next to price alone with as many trades."""
    share = float((t.dir == 1).mean()); r = X.mixed(*(once(("r", part, col, hold, trends, s), lambda s=s: X.random_entries(part, s, col, trends, hold_h=hold, stop=STOP[hold], draws=5)) for s in (1, -1)), share)
    lean = float((t.dir * (2 * t.prank - 1)).mean()); sign = 1 if lean >= 0 else -1; y, L = cut(once(("p", part, col, hold, trends, sign), lambda: price(col, sign, hold, part, trends)), len(t)); v = O.versus(t, r)
    lab.trial("outside yardstick", f"{'' if part == 'discovery' else part + ' '}price alone for {name}", y, dict(level=float(L), sign=sign), where=part, quiet=True)
    X.show(fam, name, t, y, p | dict(reading=col, hold=hold, random=float(r.net.mean()), random_diff=v["diff"], random_t=v["t"]), part, col, note=f"(price {'with' if sign == 1 else 'against'} the move, lean {lean:+.2f}) | random {r.net.mean():+.3f}, diff {v['diff']:+.3f} t {v['t']:+.1f} | {X.sides(t)}")
    return t


def regress(reads, part="discovery"):
    """What a reading says about the next 4 and 24 hours, alone and once past price moves are known. Each line is a variant."""
    h = hours(reads, part); past = ["m" + n + "_" for n in BACK] + ["place", "hot"]; dummy = O.single(X.falls(part, side=1, least=3.0)); print(f"{len(h)} coin-hours; effect on the next move, in daily ATRs, when the reading goes from its 10% to its 90% point")
    for r in reads:
        q = h[np.isfinite(h[r]) & np.isfinite(h[past]).all(axis=1)].copy(); q["x"] = np.clip(q[r], -40, 40); lo, hi = np.percentile(q.x, [10, 90])
        for y in ("f4", "f24"):
            a, b = fit(q, y, ["x"])["x"], fit(q, y, ["x"] + past)["x"]; lab.trial("outside 3 trigger" if part == "discovery" else "outside finalists", f"{'' if part == 'discovery' else part + ' '}regression next {y[1:]}h | {r}", dummy, dict(alone=a, with_price=b, lo=lo, hi=hi, rows=len(q), note="the result fields are a placeholder"), where=part, quiet=True)
            print(f"  {r:4s} next {y[1:]:>2s}h  alone {a[0] * (hi - lo):+.4f} (t {a[1]:+.1f})   with past price moves {b[0] * (hi - lo):+.4f} (t {b[1]:+.1f})   " + " | ".join(f"{nm} {z[0] * (hi - lo):+.3f} (t {z[1]:+.1f})" for nm, z in ((nm, fit(g, y, ["x"] + past)["x"]) for nm, g in (("up", q[q["T"] == 1]), ("mixed", q[q["T"] == 0]), ("down", q[q["T"] == -1])))), flush=True)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "hours":
        regress(sys.argv[2:] or ["br", "mr", "mur", "v30", "v24", "vrp"])
    elif what == "premium":
        only = sys.argv[2:]
        for hold in (4, 24):
            for col, qs in (("r", (.02, .05)), ("mr", (.02, .05)), ("mur", (.02,))):
                if only and dict(r="own", mr="market", mur="corrected")[col] not in only: continue
                for q in qs:
                    for sign, nm in ((1, "with"), (-1, "against")): judge(f"{nm} the {dict(r='own', mr='market', mur='corrected market')[col]} premium, {q:.0%} each side, {hold}h", O.single(signals(col, q, sign, hold)), col, hold, "3 trigger", q=q, sign=sign)
            print()
    elif what == "down":
        for hold in (4, 24):
            for sign, nm in ((1, "with"), (-1, "against")): judge(f"down: {nm} the market premium, 5% each side, {hold}h", O.single(signals("mr", .05, sign, hold, trends=(-1,))), "mr", hold, "4 downtrend", trends=(-1,), q=.05, sign=sign)
        for side, nm in ((1, "buy, DVOL at its 30-day high"), (-1, "short, DVOL at its 30-day low")):
            d = signals("v30", .02, 1, 24, trends=(-1,)); t = O.single(d[d.dir == side].reset_index(drop=True)); judge(f"down: {nm} (2%), 24h", t, "v30", 24, "4 downtrend", trends=(-1,), side=side)
    elif what == "more":
        for q in (.01, .10): judge(f"with the market premium, {q:.0%} each side, 24h", O.single(signals("mr", q, 1, 24)), "mr", 24, "3 trigger", q=q, sign=1)
        for hold in (12, 48): judge(f"with the market premium, 2% each side, {hold}h", O.single(signals("mr", .02, 1, hold)), "mr", hold, "3 trigger", q=.02, sign=1)
        print()
        for q, tr, nm in ((.02, ALL, "as many as 2%"), (.05, ALL, "as many as 5%"), (.05, (-1,), "downtrend, as many as 5%")):
            a = O.single(signals("mr", q, 1, 24, trends=tr)); t, L = cut(both("mr", 24, trends=tr), len(a)); judge(f"premium and price together, 24h, {nm}", t, "mr", 24, "3 trigger" if tr == ALL else "4 downtrend", trends=tr, level=float(L)); v = O.versus(t, a); print(f"{'':10s}level {L:.3f}; against the premium alone ({a.net.mean():+.3f}): {v['diff']:+.3f} t {v['t']:+.1f}")
        print()
        d = signals("v30", .02, 1, 24)
        for side, nm in ((1, "buy, DVOL at its 30-day high"), (-1, "short, DVOL at its 30-day low")): judge(f"{nm} (2%), 24h, every trend", O.single(d[d.dir == side].reset_index(drop=True)), "v30", 24, "3 trigger", side=side)
        t = O.single(pd.concat(lab.pmap(_hourly, [(s, "discovery", .02, 1, 24) for s in lab.MAJORS], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)); judge("with the market premium, 2%, 24h, read hourly", t, "mr", 24, "3 trigger", q=.02, sign=1, hourly=True)
