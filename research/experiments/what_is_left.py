"""What would have been left for a CoinDCX futures trader who looks at the chart four times a day: everything at once.

Written on 26 December 2026 before the first run. The other studies took one thing at a time: a few looks kept about 90% of the profit, futures prices and funding
took a quarter from the ten largest coins, and CoinDCX costs a little less than the 0.14% of the tests. Here all of it together, for the eight markets of main 2.5:
- candles of Binance's perpetual futures, the same prices as on CoinDCX; gold and silver from the spot quotes of the research (until 13 November 2026);
- four looks at 08:00, 13:00, 18:00 and 23:00 in India, five minutes each; a trade is joined up to 12 hours late; stops are moved at the looks only, in between only
  the resting stop order works;
- a market order and back at the cost measured on CoinDCX on 26 December 2026; gold and silver at 0.06% as in the tests, because their low fee is an offer without an end date;
- the funding really paid between entry and exit; gold and silver have none before 2026, so until then longs pay 0.01% every 8 hours and shorts get nothing.
Not included: tax, outages, a stop that is filled worse than its price.

The six coins were chosen in 2026, so all years before look better than they were. What counts is the share that is left, and the year 2026.
Expected: about two thirds of the ideal result. Nothing is decided here. If clearly less is left, "2 to 3% in a typical year" in the README is too high for this trader.

Added after the first run, which showed that funding takes half of the profit on gold and silver: does version 2.4 still hold? It put them in the places of ADA and LINK,
and that comparison had no funding in it. So both lists, and the six coins alone, with everything included. `gold=0.005` halves the funding assumed for gold and silver
before 2026 (their real funding was about 0.01% per 8 hours on average in 2026, and half of that since July).
Added last, for the guide: days off. `off=6` leaves out all looks on Sundays, `off=56` on Saturdays and Sundays (Indian time; the stop orders stay at the exchange).
    python -m experiments.what_is_left [gold=0.005] [off=6]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import lab, engine_v2 as V
from evaluate import MS
from experiments.looks_metals import conv
from experiments.turnover_futures import pages

H, M5, DAY, IST = 3_600_000, 300_000, 86_400_000, 19_800_000; LOOKS, AGE, FROM = (8, 13, 18, 23), 12, MS("2021-01-01"); METALS = {"XAUUSD": "XAUUSDT", "XAGUSD": "XAGUSDT"}
COST = dict(BTCUSDT=.00118, ETHUSDT=.00119, SOLUSDT=.00135, XRPUSDT=.0013, BNBUSDT=.0012, DOGEUSDT=.00138); OLD = dict(ADAUSDT=.00196, LINKUSDT=.00131); STEPS = ("as tested", "with funding", "CoinDCX costs", "four looks")
GOLD = next((float(x[5:]) / 100 for x in sys.argv if x.startswith("gold=")), 1e-4)                 # assumed funding of gold and silver per 8 hours before 2026, paid by longs
OFF = next((x[4:] for x in sys.argv if x.startswith("off=")), "")                                    # days of the week without a look, 0 = Monday
SETS = {"six coins, gold, silver (2.4 and 2.5)": (.1, [*COST, *METALS]), "eight coins (2.3)": (.1, [*COST, *OLD]), "the six coins alone": (.1, [*COST]), "BTC, ETH, gold": (.3, ["BTCUSDT", "ETHUSDT", "XAUUSD"]), "SOL, BNB, gold": (.3, ["SOLUSDT", "BNBUSDT", "XAUUSD"])}


def funding(sym):
    """Funding times on the clock of the candles, and the rates."""
    if sym not in METALS:
        a = np.load(os.path.join(lab.ROOT, "funding", f"{sym}.npz")); u = pages("fundingRate", "fundingTime", 1, MS("2026-01-01"), MS("2026-12-26"), 1000, symbol=sym); return np.r_[a["t"], np.array([x["fundingTime"] for x in u], "int64")], np.r_[a["r"], [float(x["fundingRate"]) for x in u]], None
    real = pages("fundingRate", "fundingTime", 1, MS("2025-12-01"), MS("2026-12-26"), 1000, symbol=METALS[sym]); t1, r1 = np.array([x["fundingTime"] for x in real], "int64"), np.array([float(x["fundingRate"]) for x in real])
    t0 = np.arange(FROM - 30 * DAY, t1[0], 8 * H); return conv(np.r_[t0, t1]), np.r_[np.full(len(t0), GOLD), r1], len(t0)


def job(sym):
    metal = sym in METALS; where = "commodities-2026" if metal else "futures"; b, f = lab.bars(sym, "1h", where), lab.bars(sym, "5m", where); ch = {k: b[k] for k in "tohlc"} | dict(step=H); v = V.VERSIONS["v2.3"]; r = V.readings(ch, H); s = V.signals(v, r)
    T, ft = b["t"], f["t"]; cost = .0006 if metal else (COST | OLD)[sym]; test = .0006 if metal else .0014; when_paid, rate, made_up = funding(sym); at = f["c"][np.clip(np.searchsorted(ft, when_paid, side="right") - 1, 0, None)]
    looks = np.array([d * DAY - IST + h * H for d in range(FROM // DAY - 3, int(T[-1] // DAY) + 30) if str((d + 3) % 7) not in OFF for h in LOOKS]); looks = np.sort(conv(looks)) if metal else looks
    def paid(t_in, t_out, d, risk):
        a, z = np.searchsorted(when_paid, [t_in, t_out], side="right"); x = rate[a:z] * at[a:z] * d / risk
        if made_up and d < 0: x = np.where(np.arange(a, z) < made_up, 0, x)
        return x.sum()
    def path(t_in, t_out, entry, d, risk, net):
        a, z = np.searchsorted(T, [t_in, t_out]); return np.r_[T[a:z], t_out] // H, np.diff(np.r_[0.0, (b["c"][a:z] - entry) * d / risk, net])
    base = V.backtest(v, ch, first=max(lab.WARMUP["1h"], int(np.searchsorted(T, FROM))), keep_open=True); out, curves = [], {k: [] for k in STEPS}
    for q in base.itertuples():
        d, risk = q.dir, abs(q.ref - q.stop); p = V.Position(v.setups[0], d, q.ref, q.stop, q.entry, q.t_in, H); k = q.i + 1; when, stops = [int(T[q.i]) + H], [q.stop]          # stop known after each closed hour
        while k < len(T) and not p.why:
            p.on_candle(int(T[k]), b["o"][k], b["h"][k], b["l"][k], b["c"][k], r["a1"][k], s["cover"][k]); k += 1
            if p.leave or p.why: break
            when.append(int(T[k - 1]) + H); stops.append(p.stop)
        over = int(T[min(k, len(T)) - 1]) + H if p.why or p.leave else 9e15; when, stops = np.array(when), np.array(stops); f0 = paid(q.t_in, q.t_out, d, risk); ideal = q.gross - test * q.entry / risk; net = [ideal, ideal - f0, q.gross - cost * q.entry / risk - f0]
        for name, x in zip(STEPS, net): curves[name].append((q.size, *path(q.t_in, q.t_out, q.entry, d, risk, x)))
        e = out_at = None
        for x in looks[np.searchsorted(looks, when[0]):]:
            now = int(np.searchsorted(ft, x + M5))
            if now >= len(ft):                                                                              # the data ends: value an open trade at the last price
                if e is not None: out_at, px = int(ft[-1]), f["c"][-1]
                break
            if e is not None:
                hit = (f["l"][last:now] <= stop) if d == 1 else (f["h"][last:now] >= stop)
                if hit.any(): z = last + int(np.argmax(hit)); o = f["o"][z]; out_at, px = int(ft[z]), o if (o - stop) * d < 0 and z > last else stop; break
            if x >= over:
                if e is not None: out_at, px = int(ft[now]), f["o"][now]
                break
            level = stops[np.searchsorted(when, x, side="right") - 1]
            if e is None:
                late = int(np.searchsorted(T, x)) - int(np.searchsorted(T, when[0])) if metal else (x - when[0]) / H
                if late > AGE or (f["o"][now] - level) * d <= 0: break
                e, stop, last, t_in = f["o"][now], level, now, int(ft[now])
            else:
                if (level - stop) * d > 0: stop = level
                if (f["o"][now] - stop) * d <= 0: out_at, px = int(ft[now]), f["o"][now]; break
                last = now
        got = ((px - e) * d - cost * e) / risk - paid(t_in, out_at, d, risk) if e is not None else 0.0
        if e is not None: curves["four looks"].append((q.size, *path(t_in, out_at, e, d, risk, got)))
        out.append((sym, q.t, q.size, d, e is not None, *net, got))
    return pd.DataFrame(out, columns=["sym", "t", "size", "dir", "joined", *STEPS]), curves, sym


if __name__ == "__main__":
    runs = lab.pmap(job, [*COST, *METALS, *OLD], 6); everything = pd.concat([x[0] for x in runs], ignore_index=True); a = everything[~everything.sym.isin(OLD)].copy(); a["year"] = pd.to_datetime(a.t, unit="ms").dt.year; curves = {x[2]: x[1] for x in runs}
    per = lambda x, k: (x["size"] * x[k]).sum() / x["size"].sum(); years = sorted(a.year.unique()); print(f"{len(a)} signals, {100 * a.joined.mean():.0f}% of them joined with four looks\n\nR per unit of risk     all   " + "".join(f"{y:>8d}" for y in years))
    for k in STEPS: print(f"{k:18s}{per(a, k):+8.3f}   " + "".join(f"{per(x, k):+8.2f}" for _, x in a.groupby("year")))
    for name, g in (("coins", a[~a.sym.isin(METALS)]), ("gold and silver", a[a.sym.isin(METALS)])): print(f"{name}: " + ", ".join(f"{k} {per(g, k):+.3f} (2026 {per(g[g.year == 2026], k):+.2f})" for k in STEPS))
    print("ADA and LINK: " + ", ".join(f"{k} {per(everything[everything.sym.isin(OLD)], k):+.3f} (2026 {per(everything[everything.sym.isin(OLD) & (everything.t >= MS('2026-01-01'))], k):+.2f})" for k in STEPS))
    lo, hi = FROM // H, MS("2027-01-01") // H; hour_year = pd.to_datetime(np.arange(lo, hi) * H, unit="ms").year.to_numpy()
    for name, (risk, markets) in SETS.items():
        print(f"\n{name}, {risk}% risk per trade: result per year in %, deepest fall")
        for k in STEPS:
            x = np.zeros(hi - lo)
            for m in markets:
                for w, h, inc in curves[m][k]: i = np.asarray(h, "int64") - lo; ok = (i >= 0) & (i < hi - lo); np.add.at(x, i[ok], w * inc[ok])
            eq = np.cumprod(1 + risk / 100 * x); fall = 1 - eq / np.maximum.accumulate(eq); last = {y: eq[hour_year == y][-1] for y in years}; ret = {y: 100 * (last[y] / last.get(y - 1, 1.0) - 1) for y in years}
            print(f"  {k:16s}" + "".join(f"{ret[y]:+8.1f}" for y in years) + f"   | average {np.mean(list(ret.values())):+.1f}, deepest fall {100 * fall.max():.1f}, in 2026 {100 * fall[hour_year == 2026].max():.1f}")
