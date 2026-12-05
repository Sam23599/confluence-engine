"""Backtest of the frozen configuration on the most recent months only, with signal and TP/SL accuracy,
on the 5-minute, 15-minute and 1-hour charts.

    python live_tracker.py --once       (brings every candle file up to date)
    python recent_backtest.py

Nothing is tuned here: weights, threshold and exits are engine.Params() as published, and the same bar
counts are used on every timeframe (as the TradingView script does), so the time stop is 96 bars: 8 hours
on 5m, 24 hours on 15m, 4 days on 1h. Only 15m was used to design the strategy. For each window
(last 180 days, last 90 days, and the days after 17 Nov 2026, when the published backtest ended) it reports
how often the direction was right, how often TP1, TP2 and the stop were reached, and the result in R,
next to random entries pushed through the same exits and costs.
Writes recent_backtest_results.json and prints Markdown tables.
"""
from __future__ import annotations
import os, json
from dataclasses import replace
import numpy as np
import pandas as pd
import engine as E
from live_tracker import TESTED, EXTRA, DATA, TF

HERE = os.path.dirname(os.path.abspath(__file__))
P55 = E.Params()
P35 = replace(E.Params(), thr=35.0)
PUBLISHED_END = pd.Timestamp("2026-11-17 13:00", tz="UTC")      # last candle of the published backtest


def load(sym, tf):
    F = E.build_features(pd.read_csv(os.path.join(DATA, f"{sym}_{tf}.csv")))
    F["step"] = TF[tf]["step"]
    sims = [E.simulate(F, st, P55) for st in E.detect(F, P55, TF[tf]["warmup"])]
    return F, sims


def random_trades(F, lo, hi, n, seed):
    rng = np.random.default_rng(seed)
    out = []
    for i in rng.integers(lo, hi, n):
        a = F["atr"][i]
        if not np.isfinite(a):
            continue
        s = 1 if rng.random() < 0.5 else -1
        st = dict(trig="R", i=int(i), dir=s, kind="market", px=np.nan, sl=F["c"][i] - s * rng.uniform(1.0, 3.0) * a,
                  exp=int(i) + 1, tpv=[], score=0.0, gate_ok=True, vol_ok=True, atr=a, comp={}, sw="")
        r = E.simulate(F, st, P55)
        if r["filled"]:
            out.append(dict(r, F=F))
    return out


def summarize(trades):
    """trades: filled simulations, each carrying its feature dict under 'F'."""
    tr = [t for t in trades if t["why"] != "EOD"]            # drop positions still open when the data ends
    if not tr:
        return dict(n=0)
    R = np.array([t["R"] for t in tr]); G = np.array([t["gross_R"] for t in tr])
    why = [t["why"] for t in tr]
    pct = lambda x: round(100 * float(np.mean(x)), 1)

    def right_after(hours):
        ok = []
        for t in tr:
            c, j = t["F"]["c"], t["fill_i"] + round(hours * 3_600_000 / t["F"]["step"])
            if j < len(c):
                ok.append((c[j] - t["entry"]) * t["dir"] > 0)
        return pct(ok) if ok else None

    wins, losses = R[R > 0], R[R <= 0]
    return dict(
        n=len(tr), win_pct=pct(R > 0), right_1h_pct=right_after(1), right_4h_pct=right_after(4),
        tp1_pct=pct([t["tp1hit"] for t in tr]), tp2_pct=pct([w == "TP2" for w in why]),
        sl_first_pct=pct([w == "SL" for w in why]), sl_after_tp1_pct=pct([w == "SL2" for w in why]),
        time_pct=pct([w == "TIME" for w in why]), gross_R=round(float(G.mean()), 3), net_R=round(float(R.mean()), 3),
        total_net_R=round(float(R.sum()), 1),
        pf=round(float(wins.sum() / -losses.sum()), 2) if losses.sum() < 0 else None,
        t=round(float(R.mean() / (R.std(ddof=1) / np.sqrt(len(R)))), 2) if len(R) > 2 else None)


def run_tf(tf):
    store = {s: load(s, tf) for s in TESTED + EXTRA}
    end = max(F["index"][-1] for F, _ in store.values())
    windows = {"last 180 days": end - pd.Timedelta(days=180), "last 90 days": end - pd.Timedelta(days=90),
               "after 17 Nov 2026 (unseen)": PUBLISHED_END}
    groups = {"BTC, ETH, SOL": TESTED, "16 other pairs": EXTRA}
    res = dict(data_end=str(end), windows={}, by_setup_180d={})
    for wname, start in windows.items():
        res["windows"][wname] = {}
        for gname, syms in groups.items():
            rows = {"score >= 55": [], "score >= 35": [], "every setup": [], "random entries": []}
            for k, sym in enumerate(syms):
                F, sims = store[sym]
                lo = int(np.searchsorted(F["index"].values, start.to_datetime64()))
                lo = max(lo, TF[tf]["warmup"])
                tag = lambda ts: [dict(t, F=F, sym=sym) for t in ts]
                rows["score >= 55"] += tag(E.portfolio(sims, P55, lo))
                rows["score >= 35"] += tag(E.portfolio(sims, P35, lo))
                rows["every setup"] += tag([t for t in sims if t["i"] >= lo and t["filled"]])
                rows["random entries"] += random_trades(F, lo, len(F["c"]) - 100, 1500, seed=7 + k)
            res["windows"][wname][gname] = {r: summarize(t) for r, t in rows.items()}
            if wname == "last 180 days":
                res["by_setup_180d"][gname] = {trig: summarize([t for t in rows["every setup"] if t["trig"] == trig])
                                               for trig in "ABCD"}
    return res


HEAD = ("| Trades | Won | Right after 1h | Right after 4h | Reached TP1 | Reached TP2 | Stopped before TP1 "
        "| Time stop | Avg before costs | Avg after costs | Total |")


def line(first, s):
    if not s.get("n"):
        return f"| {first} | 0 | | | | | | | | | | |"
    return (f"| {first} | {s['n']} | {s['win_pct']}% | {s['right_1h_pct']}% | {s['right_4h_pct']}% | {s['tp1_pct']}% "
            f"| {s['tp2_pct']}% | {s['sl_first_pct']}% | {s['time_pct']}% | {s['gross_R']:+.2f} R "
            f"| {s['net_R']:+.2f} R | {s['total_net_R']:+.1f} R |")


def main():
    res = dict(cost_round_trip=P55.fee_rt, timeframes={tf: run_tf(tf) for tf in TF})
    with open(os.path.join(HERE, "recent_backtest_results.json"), "w") as f:
        json.dump(res, f, indent=1)
    end = res["timeframes"]["15m"]["data_end"]
    print(f"Data to {end[:16]} UTC. Cost {P55.fee_rt * 100:.2f}% per round trip.\n")
    for wname in ("last 180 days", "last 90 days", "after 17 Nov 2026 (unseen)"):
        print(f"**{wname[0].upper() + wname[1:]}**\n\n| Chart | Pairs | Signals {HEAD}\n" + "| --- " * 14 + "|")
        for tf, r in res["timeframes"].items():
            for gname, rows in r["windows"][wname].items():
                for name, s in rows.items():
                    print(line(f"{tf} | {gname} | {name}", s))
        print()
    print(f"**Each setup on its own, last 180 days**\n\n| Chart | Pairs | Setup {HEAD}\n" + "| --- " * 14 + "|")
    for tf, r in res["timeframes"].items():
        for gname, per in r["by_setup_180d"].items():
            for trig, s in per.items():
                print(line(f"{tf} | {gname} | {trig}", s))


if __name__ == "__main__":
    main()
