"""One table for every version on the same candles: v1.0, v1.1 and everything in engine_v2.VERSIONS.

    python scoreboard.py discovery valid-time valid-coins      (lock-... parts only after open_lockbox.py)
    options:  --only s1.0,v2.1     --coins BTCUSDT,ETHUSDT,SOLUSDT

Results after 0.14% round-trip cost, one position at a time per coin. "net" counts every trade the same; "per_risk" is the result per
unit of money risked and differs for versions that risk less on some trades. low5 and high95 are the 90% range of per_risk from
resampling whole weeks. Trades still open on the last candle count at its close. per_year and R_yr are per coin and calendar year. fall1 is the deepest drop of the running total on the
median coin, fall_all the deepest drop when all coins are traded from one account, both in R and on closed trades.
"""
from __future__ import annotations
import json, os, sys
import numpy as np
import pandas as pd
import lab, candidates as C
from evaluate import PARTS, MS
import engine_v2 as V

LOCKED = ["SHIBUSDT", "PEPEUSDT", "APTUSDT", "ARBUSDT", "ATOMUSDT", "ETCUSDT", "XLMUSDT", "AAVEUSDT", "HBARUSDT", "FILUSDT"]
# readable only after open_lockbox.py: everything in 2026, the same split by known and locked coins, and the locked coins' older years
PARTS.update({"lock-2026": ("all", lab.MAJORS + lab.VALID_COINS + LOCKED, MS("2026-01-01"), MS("2027-01-01")),
              "lock-2026-known": ("all", lab.MAJORS + lab.VALID_COINS, MS("2026-01-01"), MS("2027-01-01")),
              "lock-2026-new": ("all", LOCKED, MS("2026-01-01"), MS("2027-01-01")),
              "lock-older-years": ("all", LOCKED, MS("2020-01-01"), MS("2026-01-01")), "gold": ("all", ["PAXGUSDT"], MS("2020-01-01"), MS("2027-01-01")),
              "lock-2026-futures": ("futures", lab.MAJORS, MS("2026-01-01"), MS("2027-01-01"))})


def v1_trades(job):
    """v1.0 as published (score 55, its own stops and targets) and v1.1 (same setups, only with the 4h trend, new exits)."""
    sym, tf, where, lo, hi = job
    b = lab.bars(sym, tf, where)
    f = os.path.join(lab.CACHE, f"v1_{where}_{tf}.parquet")
    ev = pd.read_parquet(f, filters=[("sym", "==", sym)])
    ev = ev[(ev["t"] >= lo) & (ev["t"] < hi)]
    a = lab.simulate(b, ev[(ev.riskATR >= .4) & (ev.riskATR <= 3)], lab.Exits())
    a = a[(lab.COST / a.riskpct <= .35) & a.vol_ok]
    T, A = C.ind(b, "4h", C.tr4), lab.up(lab.atr(*(C._own(b, "1h")[k] for k in "hlc")), C._own(b, "1h")["map"])
    e = ev[["i", "dir", "trig", "sym", "tf"]].drop_duplicates("i").sort_values("i")
    e = e[(T[e.i] == e.dir) & np.isfinite(A[e.i])]
    e = e.assign(sl=b["c"][e.i] - e.dir * 3 * A[e.i])                                  # market entry, no limit order
    n = lab.simulate(b, e, lab.Exits(0, 0, 0, 0, trailR=0, trail_atr=8), A)
    return {"v1.0": lab.one_at_a_time(a[a.score >= 55]), "v1.0 score 35": lab.one_at_a_time(a[a.score >= 35]), "v1.1": lab.one_at_a_time(n)}


def v2_trades(job):
    name, sym, where, lo, hi = job
    v = V.VERSIONS[name]; b = lab.bars(sym, v.chart, where)
    ch = {k: b[k] for k in "tohlc"} | dict(step=b["step"])
    first = max(lab.WARMUP[v.chart], int(np.searchsorted(b["t"], lo)))
    t = V.backtest(v, ch, first=first, keep_open=True)
    if not len(t): return t
    return t[t["t"] < hi].assign(sym=sym, tf=v.chart, filled=True, mfe=np.nan)


def table(name, t, part, years):
    """One line of the scoreboard. years: calendar years of data over all coins, after the 200 days the slow averages need."""
    s = lab.trial("scoreboard", f"{part} {name}", t, where=part, quiet=True)
    if s.get("n", 0) < 5:
        return dict(version=name, part=part, trades=s.get("n", 0))
    f = t[t.filled & (t.why != "END")]; w = f["size"].to_numpy() if "size" in f else np.ones(len(f))
    f = f.assign(r=w * f.net, w=w, end=f.t_out if "t_out" in f else f.t).sort_values("end")
    deep = lambda x: float((np.maximum.accumulate(np.r_[0, x.cumsum()]) - np.r_[0, x.cumsum()]).max())
    wk = f.t.to_numpy() // lab.WEEK; u, k = np.unique(wk, return_inverse=True); S, N = np.bincount(k, f.r), np.bincount(k, f.w)
    m = np.random.default_rng(1).multinomial(len(u), np.full(len(u), 1 / len(u)), 4000); b = (m @ S) / np.maximum(m @ N, 1e-9); mean = S.sum() / N.sum()
    se = np.sqrt(((S - mean * N) ** 2).sum()) / N.sum() * np.sqrt(len(u) / max(len(u) - 1, 1))
    side = lambda d: round(float(f[f.dir == d].net.mean()), 3) if (f.dir == d).any() else None
    return dict(version=name, part=part, trades=len(f), per_year=round(len(f) / years, 1), win=round(100 * (f.net > 0).mean(), 1), cost=round(s["cost"], 3), net=round(f.net.mean(), 3),
                per_risk=round(mean, 3), low5=round(float(np.percentile(b, 5)), 3), high95=round(float(np.percentile(b, 95)), 3), t=round(mean / se, 1), pf=round(s["pf"], 2),
                R_yr=round(f.r.sum() / years, 1), fall1=round(float(np.median([deep(x.r.to_numpy()) for _, x in f.groupby("sym")])), 1), fall_all=round(deep(f.r.to_numpy()), 1),
                coins=f"{int((f.groupby('sym').net.mean() > 0).sum())}/{f.sym.nunique()}", long=side(1), short=side(-1), hold_h=round(s["hold_h"], 1), still_open=int((f.why == "OPEN").sum()), trade_weeks=len(u))


def calendar_years(coins, where, lo, hi):
    out = 0.0
    for c in coins:
        t = np.load(os.path.join(lab.ROOT, where, f"{c}_5m.npz"))["t"]
        out += max(0, min(hi, int(t[-1])) - max(lo, int(t[0]) + 200 * 86_400_000))
    return out / (365.25 * 86_400_000)


def main():
    a = sys.argv[1:]; opt = {}
    for k in ("--only", "--coins"):
        if k in a: i = a.index(k); opt[k] = a[i + 1].split(","); del a[i:i + 2]
    only = opt.get("--only"); rows = []
    for part in a or ["discovery"]:
        where, coins, lo, hi = PARTS[part]
        coins = [c for c in coins if c in opt.get("--coins", coins)]
        lo = max(lo, lab.START) if part != "old-years" else lo
        years = calendar_years(coins, where, lo, hi)
        if not only or any(x.startswith("v1") for x in only):
            for tf in ("5m", "15m", "1h"):
                r = lab.pmap(v1_trades, [(s, tf, where, lo, hi) for s in coins], 5)
                for k in ("v1.0", "v1.1"):
                    rows.append(table(f"{k} on {tf}", pd.concat([x[k] for x in r]), part, years))
        for name in V.VERSIONS:
            if only and name not in only: continue
            t = pd.concat(lab.pmap(v2_trades, [(name, s, where, lo, hi) for s in coins], 5))
            rows.append(table(f"{name} on {V.VERSIONS[name].chart}", t, part, years))
        print(f"\n== {part}\n" + pd.DataFrame([r for r in rows if r["part"] == part]).drop(columns="part").to_string(index=False), flush=True)
    os.makedirs(os.path.join(lab.HERE, "out"), exist_ok=True)
    json.dump(rows, open(os.path.join(lab.HERE, "out", "scoreboard.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
