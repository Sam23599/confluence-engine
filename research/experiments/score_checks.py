"""How fragile is the compact trend score?   python score_checks.py exits | without | frozen | flip | sides
All on the 1-hour chart at threshold 30 unless stated. "flip" also closes a trade when the score falls back to a level.
"""
import sys
import numba as nb
from score_final import *


@nb.njit(cache=True)
def _flip(o, h, l, c, s, I, D, SL, x0, trail, a, cost):
    """Same fills as the shared simulator (stop first, gaps at the open), plus: at a close where the score, seen from the
    trade's side, is below x0, leave at the next open."""
    n, m = len(c), len(I); out = np.full((m, 7), np.nan)
    for k in range(m):
        i, d, sl = I[k], D[k], SL[k]; risk = (c[i] - sl) * d; e = o[i + 1]; out[k, 0] = -1; out[k, 1] = i + 1
        if risk <= 0 or (e - sl) * d <= 0: continue
        best, xi, xp, why = e, n - 1, c[n - 1], 7
        for j in range(i + 1, n):
            if ((l[j] <= sl) if d == 1 else (h[j] >= sl)):
                xp = sl if (j == i + 1 or (o[j] - sl) * d > 0) else o[j]; xi = j; why = 1; break
            best = max(best, h[j]) if d == 1 else min(best, l[j])
            if s[j] * d < x0 and j + 1 < n: xi, xp, why = j + 1, o[j + 1], 4; break
            if trail > 0 and (best - d * trail * a[j] - sl) * d > 0: sl = best - d * trail * a[j]
        g = (xp - e) * d / risk
        out[k, 0], out[k, 1], out[k, 2], out[k, 3] = i + 1, xi, g, g - cost * e / risk
        out[k, 4], out[k, 5], out[k, 6] = why, risk / c[i], xi - i
    return out


def always(sym, side, x, stop):
    """No score at all: in the market on one side whenever nothing is open. What the market itself paid with these exits."""
    b = lab.bars(sym, "1h"); a = lab.atr(b["h"], b["l"], b["c"]); n = len(b["c"])
    i = np.flatnonzero((b["t"] >= lab.START) & (np.arange(n) >= lab.WARMUP["1h"])); i = i[i < n - 1]
    return lab.one_at_a_time(wide_trades(b, i, np.full(len(i), side), a, x, stop))


def flip(sym, thr, x0, stop=STOP, trail=0.0, D=None, s1=None, names=READ, tf="1h"):
    """Entries are read when a 1-hour candle closes, on every chart; the stop is watched on the chart's own candles."""
    b = lab.bars(sym, tf); D = D or hourly(sym); s, a, n = score(D, names) if s1 is None else s1, D["atr"], len(b["c"])
    if tf != "1h": m = lab.htf(b, "1h")["map"]; s, a = np.nan_to_num(lab.up(s, m)), lab.up(a, m)
    d = np.where(s >= thr, 1, np.where(s <= -thr, -1, 0))
    i = np.flatnonzero((d != 0) & (b["t"] >= lab.START) & (np.arange(n) >= lab.WARMUP[tf]) & ((b["t"] + b["step"]) % 3_600_000 == 0) & np.isfinite(a)); i = i[i < n - 1]
    r = _flip(b["o"], b["h"], b["l"], b["c"], s, i, d[i], b["c"][i] - d[i] * stop * a[i], float(x0), float(trail), a, lab.COST)
    t = pd.DataFrame(dict(i=i, dir=d[i], fill_i=r[:, 0].astype(int), exit_i=r[:, 1].astype(int), gross=r[:, 2], net=r[:, 3], riskpct=r[:, 5], hold_h=r[:, 6] * b["step"] / 3.6e6, t=b["t"][i], sym=sym, tf=tf))
    t["why"] = np.where(r[:, 4] == 1, "SL", np.where(r[:, 4] == 7, "END", "SCORE")); t["filled"] = t.fill_i >= 0
    return lab.one_at_a_time(t)


# readings picked before each judged year by score_equal.py (8 per year, data up to the year before only)
PAST = {2021: ["move4h", "dist1h", "macd1h", "macd1d", "btc1d", "btc7d", "btctr", "pos30d"], 2022: ["move4h", "macd1d", "rsi1h", "btc1d", "btctr4", "btctrd", "pos7d", "pos30d"],
        2023: ["move4h", "macd4h", "macd1d", "rsi1h", "btctr4", "btctrd", "pos7d", "pos30d"], 2024: ["move4h", "macd4h", "macd1d", "rsi4h", "btc1d", "btctr4", "btctrd", "pos30d"]}


def past_score(D):
    yr = year(D["t"]); s = np.zeros(len(yr))
    for Y, names in PAST.items(): s = np.where(yr == Y, score(D, names), s)
    return s


if __name__ == "__main__":
    what = sys.argv[1]; DD = {s: hourly(s) for s in lab.MAJORS}
    def go(name, f, **p):
        tr = pd.concat([f(s) for s in lab.MAJORS]); lab.trial(FAM, f"1h trend score {name}", tr, p); split(tr); return tr
    if what == "exits":
        for stop, tm in ((2, 4), (2, 5), (3, 4), (3, 6), (3, 8), (4, 6), (4, 8), (5, 10)):
            go(f"stop {stop} trail {tm}", lambda s: trades(s, "1h", 30, lab.replace(WIDE, trail_atr=float(tm)), stop, D=DD[s]), stop=stop, trail=tm, thr=30)
        go("stop 3, 2R/3R targets", lambda s: trades(s, "1h", 30, lab.Exits(), 3, D=DD[s]), thr=30, exits="half 2R rest 3R, 96h")
        for hrs in (48, 120): go(f"stop 5, close after {hrs}h", lambda s: trades(s, "1h", 30, lab.Exits(tp1R=0, tp2R=0, max_bars=hrs), 5, D=DD[s]), thr=30, stop=5, hours=hrs)
    if what == "without":
        for r in READ: go(f"without {r}", lambda s: trades(s, "1h", 30, names=[k for k in READ if k != r], D=DD[s]), thr=30, without=r)
    if what == "frozen":                                                          # the eight picked in 2020-2022 only, judged on 2023-2024
        old = ["move4h", "macd4h", "macd1d", "rsi1h", "btctr4", "btctrd", "pos7d", "pos30d"]
        late = lambda t: t[year(t.t) >= 2023]
        for nm, names in (("picked up to 2022", old), ("final eight", READ)):
            tr = pd.concat([late(trades(s, "1h", 30, names=names, D=DD[s])) for s in lab.MAJORS]); lab.trial(FAM, f"1h trend score {nm}, judged 2023-2024", tr, dict(names=names, thr=30))
            print("      ", lab.summary(tr[tr.dir == 1], boot=0)["net"], "long", lab.summary(tr[tr.dir == -1], boot=0)["net"], "short", lab.summary(tr, boot=0)["by_year"])
    if what == "flip":
        for stop, x0, trail in ((3, 0, 0), (5, 0, 0), (3, 0, 5), (5, -30, 0), (5, 15, 0)):
            go(f"stop {stop} leave at score {x0} trail {trail}", lambda s: flip(s, 30, x0, stop, trail, D=DD[s]), stop=stop, x0=x0, trail=trail, thr=30)
    if what == "sides":
        for stop, tm in ((3, 5), (3, 8), (4, 8)):
            x = lab.replace(WIDE, trail_atr=float(tm)); S = pd.concat([trades(s, "1h", 30, x, stop, D=DD[s]) for s in lab.MAJORS])
            for side, nm in ((1, "long"), (-1, "short")):
                A = pd.concat([always(s, side, x, stop) for s in lab.MAJORS]); q = S[S.dir == side]
                lab.trial(FAM, f"1h always {nm}, stop {stop} trail {tm}", A, dict(side=side, stop=stop, trail=tm)); print("       always", lab.summary(A, boot=0)["by_year"])
                print(f"       score {nm}: net {lab.summary(q, boot=0)['net']:+.3f}", lab.summary(q, boot=0)["by_year"], "| better than always by", lab.diff(q, A))
            for cap in (10, 5):
                c = S.copy(); c["net"] = c["net"].clip(upper=cap); L, H = c[c.dir == 1], c[c.dir == -1]
                print(f"       wins cut at {cap}R: all {lab.summary(c, boot=0)['net']:+.3f} (t {lab.summary(c, boot=0)['t']:+.1f}) long {L.net.mean():+.3f} short {H.net.mean():+.3f}", lab.summary(c, boot=0)["by_year"])
            top = S.sort_values("net").tail(10); print("       ten best trades:", [(r.sym[:4], pd.to_datetime(r.t, unit="ms").strftime("%y-%m"), round(r.net, 1)) for r in top.itertuples()], "| share of total", round(top.net.sum() / S.net.sum(), 2))
    if what == "flips":
        for thr, stop, x0 in ((30, 5, -15), (30, 5, -45), (30, 3, -30), (30, 8, -30), (20, 5, -20), (40, 5, -40), (50, 5, -50)):
            go(f"thr {thr} stop {stop} leave at score {x0}", lambda s: flip(s, thr, x0, stop, 0, D=DD[s]), stop=stop, x0=x0, thr=thr)
    if what == "past":
        P = {s: past_score(DD[s]) for s in lab.MAJORS}; L = lambda t: t[year(t.t) >= 2021]
        for tm in (5, 8): go(f"walk-forward lists, stop 3 trail {tm}, 2021-2024", lambda s: L(trades(s, "1h", 30, lab.replace(WIDE, trail_atr=float(tm)), 3, D=DD[s], s1=P[s])), trail=tm, lists="past only")
        go("walk-forward lists, stop 5 leave at -30, 2021-2024", lambda s: L(flip(s, 30, -30, 5, 0, D=DD[s], s1=P[s])), stop=5, x0=-30, lists="past only")
