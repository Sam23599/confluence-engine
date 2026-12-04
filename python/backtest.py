"""
Backtest of the Confluence Engine on Binance 15-minute candles.

    python fetch_data.py BTCUSDT 15m 2022-01-01      (once per symbol)
    python backtest.py [SYMBOL ...]                  (default: BTCUSDT ETHUSDT SOLUSDT)

Design choices (weights, exits, threshold) were made on the IN-SAMPLE period only (before 2025-01-01).
The OUT-OF-SAMPLE period (2025-01-01 onward) was run once, after the configuration was frozen.
Writes backtest_results.json next to this file.
"""
from __future__ import annotations
import sys, os, json
from dataclasses import replace
import numpy as np
import pandas as pd
import engine as E

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SPLIT = pd.Timestamp("2025-01-01", tz="UTC")
SYMS = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT"]
PRIMARY = E.Params()                     # score >= 55
ACTIVE = replace(E.Params(), thr=35.0)   # score >= 35 (more trades)


def load():
    store = {}
    for sym in SYMS:
        F = E.build_features(pd.read_csv(os.path.join(DATA, f"{sym}_15m.csv")))
        split_i = int(np.searchsorted(F["index"].values, SPLIT.to_datetime64()))
        n = len(F["c"])
        store[sym] = dict(F=F, split_i=split_i, n=n, setups=E.detect(F, PRIMARY),
                          yrs_is=(split_i - E.WARMUP) / (96 * 365.25), yrs_oos=(n - split_i) / (96 * 365.25))
    return store


def period_bounds(d, period):
    return (0, d["split_i"] - 200) if period == "IS" else (d["split_i"], 10 ** 12)


def run_portfolio(store, p, period, sims_cache):
    out, yrs = [], 0.0
    for sym, d in store.items():
        key = (sym, p.fee_rt)
        if key not in sims_cache:
            sims_cache[key] = [E.simulate(d["F"], st, p) for st in d["setups"]]
        lo, hi = period_bounds(d, period)
        tr = E.portfolio(sims_cache[key], p, lo, hi)
        for t in tr:
            t["sym"] = sym
        out += tr
        yrs += d["yrs_is"] if period == "IS" else d["yrs_oos"]
    return out, yrs


def fmt(s):
    if s.get("n", 0) == 0:
        return "no trades"
    return (f"n={s['n']:5d} ({s['per_year']:5.1f}/yr/sym) win={s['win_rate']:4.1f}% gross={s['gross_avg_R']:+.3f}R "
            f"net={s['avg_R']:+.3f}R PF={s['profit_factor']:.2f} totalR={s['total_R']:+7.1f} t={s['t_stat']:+.2f}")


def equity_stats(trades, yrs_per_sym):
    """Per-symbol account view: 1% risk per trade, compounded, trades in time order."""
    res = {}
    for sym in sorted({t["sym"] for t in trades}):
        tr = sorted([t for t in trades if t["sym"] == sym], key=lambda t: t["fill_i"])
        res[sym] = E.stats(tr, yrs_per_sym[sym])
    return res


def random_baseline(store, p, period, n_per_sym=4000, seed=7):
    """Random entries (random bar, random direction, stop 1-3 ATR away) through the SAME exits and costs."""
    rng = np.random.default_rng(seed)
    out = []
    for sym, d in store.items():
        F = d["F"]
        lo, hi = period_bounds(d, period)
        lo, hi = max(lo, E.WARMUP), min(hi, d["n"] - 200)
        for i in rng.integers(lo, hi, n_per_sym):
            a = F["atr"][i]
            if not np.isfinite(a):
                continue
            s = 1 if rng.random() < 0.5 else -1
            st = dict(trig="R", i=int(i), dir=s, kind="market", px=np.nan, sl=F["c"][i] - s * rng.uniform(1.0, 3.0) * a,
                      exp=int(i) + 1, tpv=[], score=0.0, gate_ok=True, vol_ok=True, atr=a, comp={}, sw="")
            r = E.simulate(F, st, p)
            if r["filled"]:
                out.append(r)
    return out


def main():
    store = load()
    cache: dict = {}
    res: dict = dict(symbols=SYMS, split=str(SPLIT.date()), cost_round_trip=PRIMARY.fee_rt, configs={})
    yrs = {per: {s: (d["yrs_is"] if per == "IS" else d["yrs_oos"]) for s, d in store.items()} for per in ("IS", "OOS")}
    first = store[SYMS[0]]["F"]["index"]
    print(f"Data: {first[0].date()} -> {first[-1].date()}   in-sample < {SPLIT.date()} <= out-of-sample")
    print(f"Round-trip cost assumed: {PRIMARY.fee_rt * 100:.2f}% of notional; risk 1% of equity per trade\n")

    for name, p in (("PRIMARY score>=55", PRIMARY), ("ACTIVE  score>=35", ACTIVE)):
        res["configs"][name] = {}
        for per in ("IS", "OOS"):
            tr, y = run_portfolio(store, p, per, cache)
            s = E.stats(tr, y)
            print(f"{name}  {per:3s}  {fmt(s)}")
            by_trig = {t: E.stats([x for x in tr if x["trig"] == t], y) for t in "ABCD"}
            by_sym = equity_stats(tr, yrs[per])
            for t, st in by_trig.items():
                if st.get("n"):
                    print(f"      trigger {t}: {fmt(st)}")
            for sym, st in by_sym.items():
                print(f"      {sym}: {fmt(st)}  return={st['ret_pct']:+.1f}%  maxDD={st['max_dd_pct']:.1f}%")
            res["configs"][name][per] = dict(all=s, by_trigger=by_trig, by_symbol=by_sym)
        print()

    print("Cost sensitivity (out-of-sample and in-sample, net R per trade):")
    res["cost_sensitivity"] = {}
    for name, p in (("PRIMARY", PRIMARY), ("ACTIVE", ACTIVE)):
        for fee in (0.0, 0.0007, 0.0014, 0.0020):
            pp = replace(p, fee_rt=fee)
            row = {}
            for per in ("IS", "OOS"):
                tr, y = run_portfolio(store, pp, per, cache)
                row[per] = E.stats(tr, y)
            res["cost_sensitivity"][f"{name}@{fee}"] = row
            print(f"  {name:8s} cost {fee * 100:.2f}%:  IS n={row['IS'].get('n', 0):4d} net={row['IS'].get('avg_R', 0):+.3f}R t={row['IS'].get('t_stat', 0):+.2f}"
                  f"   OOS n={row['OOS'].get('n', 0):4d} net={row['OOS'].get('avg_R', 0):+.3f}R t={row['OOS'].get('t_stat', 0):+.2f}")
    print()

    print("Each trigger on its own, every setup, no score filter (independent trades):")
    res["raw_triggers"] = {}
    for per in ("IS", "OOS"):
        for t in "ABCD":
            tr = []
            for sym, d in store.items():
                lo, hi = period_bounds(d, per)
                tr += [x for x in cache[(sym, PRIMARY.fee_rt)] if x["filled"] and x["trig"] == t and lo <= x["i"] < hi]
            s = E.stats(tr, sum(yrs[per].values()))
            res["raw_triggers"][f"{t}_{per}"] = s
            print(f"  {per:3s} {t}: {fmt(s)}")
    print()

    print("Score bucket vs outcome (every setup, independent; does a higher score mean a better trade?):")
    res["score_buckets"] = {}
    for per in ("IS", "OOS"):
        rows = []
        for sym, d in store.items():
            lo, hi = period_bounds(d, per)
            rows += [(x["score"], x["gross_R"], x["R"]) for x in cache[(sym, PRIMARY.fee_rt)] if x["filled"] and lo <= x["i"] < hi]
        df = pd.DataFrame(rows, columns=["score", "g", "R"])
        df["b"] = pd.cut(df.score, [-100, 10, 25, 40, 55, 100])
        g = df.groupby("b", observed=True).agg(n=("R", "size"), win=("g", lambda x: round(100 * (x > 0).mean(), 1)),
                                               gross=("g", "mean"), net=("R", "mean")).round(3)
        res["score_buckets"][per] = {str(k): v for k, v in g.to_dict("index").items()}
        print(f"  {per}:\n{g.to_string()}")
    print()

    print("Random-entry baseline (same exits, same costs):")
    res["random_baseline"] = {}
    for per in ("IS", "OOS"):
        s = E.stats(random_baseline(store, PRIMARY, per), sum(yrs[per].values()))
        res["random_baseline"][per] = s
        print(f"  {per:3s}: {fmt(s)}")

    json.dump(res, open(os.path.join(HERE, "backtest_results.json"), "w"), indent=1, default=float)
    print("\nwrote backtest_results.json")


if __name__ == "__main__":
    main()
