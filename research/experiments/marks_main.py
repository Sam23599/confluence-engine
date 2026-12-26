"""Buy and sell marks left at the exchange: does main 2.5 survive orders that fill on a touch, instead of waiting for the hourly close?

Written on 26 December 2026 before the first run. The trader looks at the chart a few times a day and lets the exchange do the rest: a waiting stop order to buy, one
to sell short, each with its stop loss attached. The rules of 2.5 want an hour that CLOSES beyond the level. A waiting order fills on the first touch, so it gets a
better price, but also every false break. Nothing here changes a signal or a version; it is only about how orders are placed.

Six coins of the watchlist, futures prices, CoinDCX's costs, funding really paid, looks at 08:00, 13:00, 18:00 and 23:00 in India, orders placed five minutes later.
  join     the routine of the guide: at each look join what the script shows and is up to 12 hours old, move the stops, close what is over. No waiting orders to open
  marks    the same, and while the script shows no trade, two orders wait until the next look: buy at the higher of the 20-day high and the price of 30 days ago, sell
           short at the lower of the 20-day low and that price (none while the daily trend is fully up). While a pullback is set up, its mark is the 1-hour EMA 200.
           Stop loss 3 ATR from the mark. At the next look the script decides: it shows the trade -> keep it with the script's stop; an hour has closed and it shows
           none -> close it. A trade that was stopped out is not taken again
  alone    marks without the script: a filled trade is kept until its own stop, moved at the looks to 8 ATR behind the best price since the entry
  tp2, tp3, tp5   join and marks with a take-profit resting at 2, 3 or 5 times the risk
A mark is filled `slip` worse than its price (0.05% of the price, and 0.15% as a bad case), on top of the normal costs. Inside a 5-minute candle the stop comes first, also
in the candle that fills the mark.

Decided beforehand. Marks become an allowed way to enter in the guide only if, on six coins at 0.1% risk from 2021 to 2026 and with 0.05% slip,
  - the account makes at least 95% of what joining makes, with a deepest fall at most a fifth larger, and
  - 2026 is not more than one percentage point worse.
Otherwise the guide says: leave the stop loss at the exchange, but no order to open. The take-profits: the guide keeps "no target" unless one of them makes more than no target
in the account at the same deepest fall, in 2021 to 2025 and in 2026.
Expected: about the same as joining; targets worse.

Repaired after the first run, because an independent check found three errors. (1) In the 5-minute candle that fills a mark the stop was also tested against prices from before
the fill: 35 false stops, one of them on the best trade of 2023. Such a candle is now looked at minute by minute. (2) An order is only placed while the price has not
passed its mark. (3) A script trade that began in the hour before the fill counts as the same trade. Together they lift marks from +7.8 to +8.8% a year; the decision
stays the same. Added: "again" lets the script close at the target too, so that it is free for the next signal.
    python -m experiments.marks_main"""
import functools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, engine_v2 as V
from evaluate import MS
from experiments import what_is_left
from experiments.what_is_left import COST, DAY, FROM, H, IST, M5
from experiments.turnover_futures import ask

funding = functools.lru_cache(None)(what_is_left.funding)

LOOKS, AGE, N = (8, 13, 18, 23), 12, 480
PLANS = {"join": {}, "marks": dict(marks=1), "marks, 0.15% slip": dict(marks=1, slip=.0015), "breakout marks only": dict(marks=1, pull=0), "alone": dict(marks=1, alone=1),
         **{f"join, target {k} R": dict(tp=k) for k in (2, 3, 5)}, **{f"marks, target {k} R": dict(marks=1, tp=k) for k in (2, 3, 5)},
         **{f"join, {k} R, again": dict(tp=k, again=1) for k in (2, 3, 5)}}


@functools.lru_cache(None)
def minutes(sym, t): return np.array([x[1:5] for x in ask("klines", symbol=sym, interval="1m", startTime=t, endTime=t + M5 - 1, limit=5)], float)


def stopped(sym, t, mark, stop, d):
    """Was the stop reached after the fill, inside the 5-minute candle that filled the mark? In the minute of the fill only if that minute opened on the right side of the stop."""
    o, h, l, _ = minutes(sym, t).T; k = int(np.argmax((h >= mark) if d == 1 else (l <= mark))); beyond = (l <= stop) if d == 1 else (h >= stop); return bool(beyond[k + 1:].any() or (beyond[k] and (o[k] - stop) * d > 0))


def with_target(v, ch, s, r, first, tp):
    """The script's trades if it closed at the target itself and was free for the next signal."""
    n, out, i = len(ch["c"]), [], first
    while i < n - 1:
        d, stop, ref, e = int(s["dir"][i]), s["stop"][i], ch["c"][i], ch["o"][i + 1]
        if not d or (e - stop) * d <= 0: i += 1; continue
        p, goal, j = V.Position(v.setups[0], d, ref, stop, e, int(ch["t"][i + 1]), H), ref + d * tp * abs(ref - stop), i
        while j < n - 1 and not p.why:
            j += 1; safe = p.leave or ((ch["l"][j] > p.stop) if d == 1 else (ch["h"][j] < p.stop))
            if safe and not p.leave and ((ch["h"][j] >= goal) if d == 1 else (ch["l"][j] <= goal)): break
            p.on_candle(int(ch["t"][j]), ch["o"][j], ch["h"][j], ch["l"][j], ch["c"][j], r["a1"][j], s["cover"][j])
        out.append(dict(i=i, dir=d, ref=ref, stop=stop, entry=e, t_in=int(ch["t"][i + 1]), size=float(s["size"][i]), end=j)); i = j                       # a signal at the close of the exit candle may be taken
    return pd.DataFrame(out)


def script(b, r, s, base, v):
    """What the script shows after each closed hour: direction, number of the trade, stop. Direction 0 = no trade, 9 = "close it now"."""
    n = len(b["t"]); side, which, stop = np.zeros(n, int), np.full(n, -1), np.full(n, np.nan)
    for no, q in enumerate(base.itertuples()):
        p = V.Position(v.setups[0], q.dir, q.ref, q.stop, q.entry, q.t_in, H); side[q.i], which[q.i], stop[q.i] = q.dir, no, q.stop; k = q.i + 1
        while k < n:
            p.on_candle(int(b["t"][k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k], s["cover"][k])
            if p.why or k == getattr(q, "end", -1): break
            if p.leave: side[k] = 9; break
            side[k], which[k], stop[k] = q.dir, no, p.stop; k += 1
    return side, which, stop


def job(j):
    sym, plan = j; o = PLANS[plan]; marks, pull, alone, slip, tp = o.get("marks", 0), o.get("pull", 1), o.get("alone", 0), o.get("slip", .0005), o.get("tp", 0)
    b, f = lab.bars(sym, "1h", "futures"), lab.bars(sym, "5m", "futures"); ch = {k: b[k] for k in "tohlc"} | dict(step=H); v = V.VERSIONS["v2.3"]; r = V.readings(ch, H); s = V.signals(v, r); T, ft = b["t"], f["t"]
    first = max(lab.WARMUP["1h"], int(np.searchsorted(T, FROM))); base = with_target(v, ch, s, r, first, tp) if o.get("again") else V.backtest(v, ch, first=first, keep_open=True); side, which, stops = script(b, r, s, base, v); hi, lo = V.highest(b["h"], N), V.lowest(b["l"], N)
    looks = np.array([d * DAY - IST + h * H for d in range(FROM // DAY - 1, int(T[-1] // DAY) + 2) for h in LOOKS]); looks = looks[(looks >= T[first] + H) & (looks + M5 <= ft[-1])]; cost = COST[sym]
    when_paid, rate, _ = funding(sym); at = f["c"][np.clip(np.searchsorted(ft, when_paid, side="right") - 1, 0, None)]; out, curve = [], []; pos = None; done = -1; blocked = 0

    def shut(z, px, why):
        """Close the open position in 5-minute candle z at price px."""
        nonlocal pos
        q, pos = pos, None; t = int(ft[z]); a, e = np.searchsorted(when_paid, [q["t"], t], side="right"); paid = (rate[a:e] * at[a:e]).sum() * q["d"] / q["risk"]
        net = (px - q["entry"]) * q["d"] / q["risk"] - (cost + (slip if q["mark"] else 0)) * q["entry"] / q["risk"] - paid; out.append((sym, q["t"], t, q["d"], q["size"], q["mark"] > 0, why, net)); a, e = np.searchsorted(T, [q["t"], t])
        curve.append((q["size"], np.r_[T[a:e], t] // H, np.diff(np.r_[0.0, (b["c"][a:e] - q["entry"]) * q["d"] / q["risk"], net])))

    for m, x in enumerate(looks):
        now = int(np.searchsorted(ft, x + M5)); end = int(np.searchsorted(ft, looks[m + 1] + M5)) if m + 1 < len(looks) else len(ft); i = int(np.searchsorted(T, x - H, side="right")) - 1; px = f["o"][now]
        if pos:                                                                                                              # 1. the open position
            d = pos["d"]; a1 = r["a1"][i]
            if alone:
                k = np.searchsorted(ft, pos["t"]); best = f["h"][k:now].max() if d == 1 else f["l"][k:now].min(); level = max(pos["stop"], best - 8 * a1) if d == 1 else min(pos["stop"], best + 8 * a1); a = int(np.searchsorted(T, pos["t"], side="right")) - 1
                pos["stop"] = level
                if (px - level) * d <= 0 or (d == -1 and s["cover"][max(a, pos["seen"] + 1):i + 1].any()): shut(now, px, "look")
                else: pos["seen"] = i
            else:
                if pos["no"] < 0 and side[i] == d and base.i[which[i]] > pos["seen"]: pos["no"] = done = which[i]                    # the script has taken the trade too
                if pos["no"] >= 0:
                    if which[i] != pos["no"]: shut(now, px, "over")
                    else:
                        pos["stop"] = max(pos["stop"], stops[i]) if d == 1 else min(pos["stop"], stops[i])
                        if (px - pos["stop"]) * d <= 0: shut(now, px, "look")
                elif i >= pos["hour"]: shut(now, px, "false")                                                               # the hour of the entry has closed and the script shows nothing
        if pos is None and not alone and side[i] in (1, -1) and which[i] > done:                                                 # 2. join what the script shows
            q = base.iloc[which[i]]; d = int(q.dir)
            if blocked and d == blocked[0] and q.i > blocked[1]: done = which[i]                                                    # already taken by a mark and stopped out
            elif x - (T[int(q.i)] + H) <= AGE * H and (px - stops[i]) * d > 0:
                risk = abs(q.ref - q.stop); goal = q.ref + d * tp * risk if tp else None; done = which[i]
                if not tp or (goal - px) * d > 0: pos = dict(d=d, entry=px, t=int(ft[now]), stop=stops[i], risk=risk, size=q["size"], mark=False, no=which[i], tp=goal)     # target already passed: leave it alone
        blocked = 0; order = {}
        if pos is None and marks and (alone or side[i] == 0) and i + 1 < len(T):                                                  # 3. leave marks until the next look
            day, four, a1, avg, ago = r["d_trend"][i + 1], r["q_trend"][i + 1], r["a1"][i], r["e200"][i], b["c"][i + 1 - V.MONTH]; order[1] = max(hi[i], ago)
            if not day > .9: order[-1] = min(lo[i], ago)
            if pull and day > .9 and four < -.3 and b["c"][i] <= avg and avg > ago: order[1] = min(order[1], avg)
            if pull and day < -.9 and four > .3 and b["c"][i] >= avg and avg < ago: order[-1] = max(order[-1], avg)
            order = {d: x for d, x in order.items() if (x - px) * d > 0}                                                         # a waiting order cannot rest at a price already passed
        z = now
        if order:
            up, dn = f["h"][now:end] >= order.get(1, np.inf), f["l"][now:end] <= order.get(-1, -np.inf); hit = up | dn
            if hit.any():
                z = now + int(np.argmax(hit)); d = 1 if up[z - now] and not (dn[z - now] and abs(f["o"][z] - order[-1]) < abs(f["o"][z] - order[1])) else -1; mark = order[d]; e = max(mark, f["o"][z]) if d == 1 else min(mark, f["o"][z])
                risk = 3 * a1; pos = dict(d=d, entry=e, t=int(ft[z]), stop=mark - d * risk, risk=risk, size=1.0 if d == 1 else v.short_risk, mark=mark, no=-1, tp=mark + d * tp * risk if tp else None, seen=i, hour=int(np.searchsorted(T, ft[z], side="right")) - 1)
                if (e - pos["stop"]) * d <= 0: pos = None
        if pos:                                                                                                              # 4. what the exchange does until the next look
            d = pos["d"]; S = (f["l"][z:end] <= pos["stop"]) if d == 1 else (f["h"][z:end] >= pos["stop"]); G = np.zeros(end - z, bool) if pos["tp"] is None else (f["h"][z:end] >= pos["tp"]) if d == 1 else (f["l"][z:end] <= pos["tp"])
            if pos["mark"] and pos["no"] < 0 and int(ft[z]) == pos["t"] and S[0]: S[0] = S[0] and stopped(sym, int(ft[z]), pos["mark"], pos["stop"], d)
            if (S | G).any():
                k = z + int(np.argmax(S | G)); o5 = f["o"][k]; fresh = int(ft[k]) == pos["t"]
                if pos["mark"] and pos["no"] < 0: blocked = d, pos["seen"]
                if S[k - z]: shut(k, o5 if (o5 - pos["stop"]) * d < 0 and not fresh else pos["stop"], "stop")
                else: shut(k, pos["tp"], "target")
    if pos: shut(len(ft) - 1, f["c"][-1], "end")
    return pd.DataFrame(out, columns="sym t t_out dir size mark why net".split()), curve


def account(curves, risk):
    """Result per year in %, deepest fall, and the deepest fall inside 2026."""
    lo, hi = FROM // H, MS("2027-01-01") // H; x = np.zeros(hi - lo); year = pd.to_datetime(np.arange(lo, hi) * H, unit="ms").year.to_numpy()
    for w, h, inc in curves: i = np.asarray(h, "int64") - lo; ok = (i >= 0) & (i < hi - lo); np.add.at(x, i[ok], w * inc[ok])
    eq = np.cumprod(1 + risk / 100 * x); fall = 1 - eq / np.maximum.accumulate(eq); last = {y: eq[year == y][-1] for y in range(2021, 2027)}; return {y: 100 * (last[y] / last.get(y - 1, 1.0) - 1) for y in last}, 100 * fall.max(), 100 * fall[year == 2026].max()


if __name__ == "__main__":
    jobs = [(c, p) for p in PLANS for c in COST]; res = dict(zip(jobs, lab.pmap(job, jobs, 8)))
    for title, coins, risk in (("six coins, 0.1% risk per trade", [*COST], .1), ("SOL, BNB, XRP, 0.5% risk per trade", ["SOLUSDT", "BNBUSDT", "XRPUSDT"], .5)):
        print(f"\n{title}\n{'':22s}trades/yr  won   avg win  avg loss  per unit of risk (2026)   | % per year " + "".join(f"{y:>7d}" for y in range(2021, 2027)) + "  average  fall  fall 2026")
        for p in PLANS:
            t = pd.concat([res[c, p][0] for c in coins]); n = t.net; new = t.t >= MS("2026-01-01"); per = lambda y: (y["size"] * y.net).sum() / y["size"].sum(); yr, fall, f26 = account([q for c in coins for q in res[c, p][1]], risk)
            print(f"{p:22s}{len(t) / 5.98:7.0f}  {100 * (n > 0).mean():4.0f}%  {n[n > 0].mean():+7.2f}  {n[n <= 0].mean():+7.2f}   {per(t):+.3f} ({per(t[new]):+.2f})             | {'':10s}" + "".join(f"{yr[y]:+7.1f}" for y in yr) + f"   {np.mean(list(yr.values())):+5.1f}  {fall:5.1f}  {f26:5.1f}")
            if title.startswith("six"): lab.trial("marks", p, t.assign(filled=True, tf="1h", gross=t.net, hold_h=(t.t_out - t.t) / H, w=t["size"]), PLANS[p], where="futures 2021-26", quiet=True)
    t = pd.concat([res[c, "marks"][0] for c in COST]); m = t[t.mark]; print("\nmarks: how the filled ones ended, average result\n" + m.groupby("why").net.agg(["size", "mean"]).round(2).to_string(), f"\njoined at a look instead: {(~t.mark).sum()} trades, {t[~t.mark].net.mean():+.2f} R")
