"""The rules that may go to the checks, written down before the checks are opened, with their stress tests.
    python -m experiments.outside_frozen               stress tests on discovery
    python -m experiments.outside_frozen check         one look at both checks (majors in 2025; seven other coins 2020 to 2025)

Nothing reached the mark of outside_core.py on discovery. These four are near misses (t of 2 or more against at least one of their yardsticks), so whatever the checks say they are "not proven":

premium 2%      mr = rank of Bitcoin's Coinbase premium (middle value of the last hour minus middle value of the last day) among its last 8640 five-minute values. At a 5-minute close: mr >= 0.98 buy,
                mr <= 0.02 short, any of the coins, at the next open. Stop 3 x ATR(14) of the last closed 1h candle, out after 24 hours. One trade at a time per coin.
                Discovery: +0.123 R (t 3.4), 0.15 better than random entries (t 4.4), but only 0.05 better than price alone at its own 30-day extremes (t 1.1).
premium down    the same at 0.95 / 0.05, only in a full daily downtrend of the coin. +0.111 R (t 2.9), 0.14 better than random (t 3.7), 0.15 better than price alone (t 2.8).
DVOL high       v30 >= 0.98 (rank of the last known hourly DVOL close in its last 720 values): buy, same stop, 24 hours. +0.197 R (t 2.6), 0.23 better than random (t 3.2), but only 0.08 better than
                buying at a 30-day high of the ATR or after a one-day fall (t about 1).
main + premium  main 2.3, but a long only when Bitcoin's premium without the USDT rate (Coinbase BTC-USD / (Binance BTC-USDT x Coinbase USDT-USD), middle value of the last hour) is above zero, a short
                only when it is below. +0.422 R per unit of risk against +0.334 for main 2.3 on the same dates (0.09 better, t 2.3).

What counts as "held up" on a check: positive after costs, better than random entries (main: than main 2.3 itself) and not worse than price alone at the same number of trades (DVOL: than a high ATR).
Bitcoin's premium and DVOL are the same for all coins, so the seven other coins repeat the discovery weeks of 2020 to 2024 on other coins; only 2025 is new in time. Years are therefore printed apart."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lab
from evaluate import PARTS
from experiments import oi_core as O, outside_core as X, outside_disguise as Z, outside_trigger as R
from experiments.final_main_filters import rule as main23

FROZEN = "2026-12-26 09:12"                                              # time at which RULES was closed
RULES = {"premium 2%": dict(col="mr", q=.02, sign=1, hold=24), "premium down": dict(col="mr", q=.05, sign=1, hold=24, trends=(-1,)), "DVOL high": dict(col="v30", q=.02, sign=1, hold=24, side=1),
         "main + premium": dict(main="mu")}


def trigger(name, part="discovery"):
    """Trades of a rule that fires at an extreme of a reading."""
    r = RULES[name]; d = R.signals(r["col"], r["q"], r["sign"], r["hold"], part, r.get("trends", R.ALL)); d = d[d.dir == r["side"]].reset_index(drop=True) if r.get("side") else d; return O.single(d)


# --------------------------------------------------------------------------- main 2.3, every signal followed on its own, so that a filter frees the place for the next signal
def corrected(sym, where, span=12, least=4):
    """The premium with the USDT rate taken out, in 0.01%, middle value over `span` 5-minute candles, on the grid of outside_core."""
    _, n = X.binance(sym, where); raw = X.stored(sym, where)["raw"].astype(float); z = X.source("cb_USDT-USD"); rate = X.middle(X.on_grid(z["t"], z["c"], n), 12, 3); return X.middle(raw[:n] - 1e4 * np.log(rate), span, least)


def _main(j):
    sym, part = j; where, _, lo, hi = PARTS[part]; k = X.coin(sym, part, "1h"); b = k["b"]; ev, x, A, leave = main23(b, b, p30=True, b30=True); i = ev.i.to_numpy(); ev = ev[(i >= lab.WARMUP["1h"]) & (b["t"][i] >= max(lo, lab.START)) & (b["t"][i] < hi)].reset_index(drop=True)
    i, d = ev.i.to_numpy(), ev.dir.to_numpy(); ev["w"], ev["T"], ev["mu"], ev["u"] = np.where(d == 1, 1.0, .5), k["T"][i], k["mu"][i], k["u"][i]; ev["mu24"] = X.at_close(b, dict(x=corrected("BTCUSDT", where, 288, 96)))["x"][i]
    t = lab.simulate(b, ev, x, A, leave); R0 = t.risk.to_numpy(); q = lab.simulate(b, ev.assign(i=np.minimum(i + 1, len(b["c"]) - 2)), x, A, leave); t["late"] = np.where(q.filled, (q.gross * q.risk - lab.COST * q.entry) / R0, 0.0)             # one hour late, stop price and risk unit as planned
    def slip(net, w, g): out = w.entry.to_numpy() + d * g * w.risk.to_numpy(); xi = w.exit_i.to_numpy(); far = np.where(d == 1, out - b["l"][xi], b["h"][xi] - out); return net - np.where(np.isin(w.why, ["SL", "TRAIL"]), .25 * np.maximum(far, 0) / R0, 0)
    t["slip"], t["both"] = slip(t.net.to_numpy(), t, t.gross.to_numpy()), np.where(q.filled, slip(t.late.to_numpy(), q.fillna(0), q.gross.fillna(0).to_numpy()), 0.0); return t[t.filled & (t.why != "END")]


def main_signals(part="discovery"): return pd.concat(lab.pmap(_main, [(s, part) for s in PARTS[part][1]], 5), ignore_index=True).sort_values(["sym", "i"], kind="stable").reset_index(drop=True)


def side(d, col="mu"):
    """Signals with a reading: those with the premium on their side, and the others; one trade at a time in each group. Also the plain edition on the same rows."""
    d = d[np.isfinite(d[col])].reset_index(drop=True); m = d.dir * d[col] > 0; return O.single(d[m].reset_index(drop=True)), O.single(d[~m].reset_index(drop=True)), O.single(d)


def report_side(name, d, part, col="mu", fam="finalists"):
    a, b, base = side(d, col); v, s, z = X.wversus(a, b), X.wversus(a), X.wversus(a, base); y = X.years("mu", part); q = lab.trial("outside " + fam, name if part == "discovery" else f"{part} {name}", a, dict(risk_mean=X.wmean(a), risk_t=s["t"], rest=X.wmean(b), diff=v["diff"], diff_t=v["t"], base=X.wmean(base)), where=part, quiet=True)
    lab.trial("outside yardstick", f"{'' if part == 'discovery' else part + ' '}main 2.3 on the same dates, for {name}", base, dict(risk_mean=X.wmean(base)), where=part, quiet=True)
    print(f"{name}: n={len(a)} {len(a) / y:.1f}/yr win {q['win']:.0f}% {X.wmean(a):+.3f} R per unit of risk (t {s['t']:+.1f}, {q['weeks']} weeks) | main 2.3 on the same dates n={len(base)} {X.wmean(base):+.3f} (t {X.wversus(base)['t']:+.1f}), better by {z['diff']:+.3f} (t {z['t']:+.1f}) | signals thrown out n={len(b)} {X.wmean(b):+.3f}, difference {v['diff']:+.3f} (t {v['t']:+.1f}, with 4-week blocks {X.wversus(a.assign(t=a.t // 4), b.assign(t=b.t // 4))['t']:+.1f})")
    return a, b, base


def stress_side(a, base):
    f = lambda t, c: f"{(t.w * t[c]).sum() / t.w.sum():+.3f}"; g = lambda t: (t.w * t.net).groupby(t.t // lab.WEEK).sum().sort_values(ascending=False); yr = lambda t: pd.to_datetime(t.t, unit="ms").dt.year; h = lambda t: f"{X.wmean(t):+.2f} ({len(t)})" if len(t) else "none"; s = g(a); top = s.index[:5]
    print("    kept / main 2.3: " + " | ".join(f"{nm} {f(a, c)} / {f(base, c)}" for nm, c in (("as is", "net"), ("one hour late", "late"), ("stops filled 1/4 down to the low", "slip"), ("both", "both"))) + f" | best 5 weeks {s.iloc[:5].sum() / s.sum():.0%}, without them {X.wmean(a[~(a.t // lab.WEEK).isin(top)]):+.3f}")
    print("    by year, kept / main 2.3: " + " | ".join(f"{y}: {h(a[yr(a) == y])} / {h(base[yr(base) == y])}" for y in sorted(set(yr(base)))) + " || long " + h(a[a.dir == 1]) + " / " + h(base[base.dir == 1]) + ", short " + h(a[a.dir == -1]) + " / " + h(base[base.dir == -1]) + " || coins better " + f"{sum(X.wmean(a[a.sym == s]) > X.wmean(base[base.sym == s]) for s in base.sym.unique() if (a.sym == s).any())}/{base.sym.nunique()}", flush=True)


# --------------------------------------------------------------------------- the trigger rules under worse conditions
def _stress(j):
    sym, part, t, hold = j; k = X.coin(sym, part); b = k["b"]; i, d = t.i.to_numpy(), t.dir.to_numpy(); R0 = t.risk.to_numpy(); n = int(hold * 12); t = t.copy(); m = len(b["c"])
    sl = b["c"][i] - d * R0; q = lab.simulate(b, pd.DataFrame(dict(i=np.minimum(i + 1, m - 2), dir=d, sl=sl)), lab.Exits(0, 0, 0, max_bars=n), k["U"])       # one candle late, stop and risk unit as planned
    t["late"] = np.where(q.filled, (q.gross * q.risk - lab.COST * q.entry) / R0, 0.0); t["missed"] = ~q.filled.to_numpy()
    def slip(x, why, xi, e, g, risk): out = e + d * g * risk; far = np.where(d == 1, out - b["l"][xi], b["h"][xi] - out); return x - np.where(why == "SL", .25 * np.maximum(far, 0) / R0, 0)
    t["slip"] = slip(t.net.to_numpy(), t.why.to_numpy(), t.exit_i.to_numpy(), t.entry.to_numpy(), t.gross.to_numpy(), R0)
    t["both"] = np.where(q.filled, slip(t.late.to_numpy(), q.why.to_numpy(), q.exit_i.to_numpy(), q.entry.fillna(0).to_numpy(), q.gross.fillna(0).to_numpy(), q.risk.fillna(0).to_numpy()), 0.0)
    if sym in lab.MAJORS:                                                # prices and funding of the perpetual futures (a short needs them)
        z = np.load(os.path.join(lab.ROOT, "funding", f"{sym}.npz")); ok = z["t"] < X.G.END; ft, c = z["t"][ok], np.r_[0, np.cumsum(z["r"][ok])]; at = lambda y: c[np.searchsorted(ft, y)]
        x = t.exit_i.to_numpy(); t["fund"] = -(at(b["t"][x] + b["step"]) - at(b["t"][t.fill_i.to_numpy()])) * d / t.riskpct.to_numpy()
        f = lab.bars(sym, "5m", "futures"); assert f["t"][-1] < X.G.END; w = np.searchsorted(f["t"], b["t"][i]); ok = w < len(f["t"]) - 1; w = np.minimum(w, len(f["t"]) - 2); ok &= f["t"][w] == b["t"][i]
        p = lab.simulate(f, pd.DataFrame(dict(i=w, dir=d, sl=f["c"][w] - d * R0)), lab.Exits(0, 0, 0, max_bars=n)); t["perp"] = np.where(ok & p.filled, p.net, np.nan)
    return t


def stress(t, hold, part, col="net"):
    t = pd.concat(lab.pmap(_stress, [(s, part, g, hold) for s, g in t.groupby("sym")], 5), ignore_index=True); m = lambda c: f"{t[c].mean():+.3f}"; f5, rest = O.five_weeks(t); w4 = O.versus(t.assign(t=t.t // 4), t.assign(t=t.t // 4, net=0.))
    o = f"    as is {m('net')} | one candle late {m('late')} ({t.missed.mean():.1%} missed) | stops filled 1/4 down to the low {m('slip')} | both {m('both')}"
    if "fund" in t: o += f" | futures prices {t.perp.mean():+.3f}, funding {t.fund.mean():+.3f}"
    print(o + f"\n    best 5 weeks {f5:.0%} of the profit, without them {rest:+.3f} | t with 4-week blocks {w4['t']:+.1f} | worst trade {t.net.min():+.1f} R | coins + {int((t.groupby('sym').net.mean() > 0).sum())}/{t.sym.nunique()}: " + " ".join(f"{s[:-4]} {g.mean():+.2f}" for s, g in t.groupby("sym").net) +
          f"\n    {X.by_year(t)} | {X.sides(t)} | daily trend up/mixed/down " + "/".join(f"{t.net[t['T'] == q].mean():+.2f} ({(t['T'] == q).sum()})" for q in (1, 0, -1)), flush=True); return t


if __name__ == "__main__":
    if sys.argv[1:] == ["neighbours"]:                                    # the last three variants of question 2 (see outside_core)
        d = main_signals()
        for nm, c in (("main 2.3, corrected market premium on the side, realistic", "mu"), ("main 2.3, own corrected premium on the side", "u"), ("main 2.3, corrected market premium of 24 hours on the side", "mu24")): a, b, base = report_side(nm, d, "discovery", c, "2 main"); stress_side(a, base)
        raise SystemExit
    check = "check" in sys.argv; assert not check or (FROZEN and 0 < len(RULES) <= 4), "nothing is frozen"
    if check:                                                             # the look cannot be repeated: every file behind the rules must reach the end of 2025
        for f, step in (("cb_BTC-USD", X.GRID), ("cb_USDT-USD", X.GRID), ("dvol_BTC", X.HOUR), ("dvol_ETH", X.HOUR)): last = X.source(f)["t"][-1]; assert X.G.END - 3 * step <= last + step <= X.G.END, f"{f} ends at {np.datetime64(int(last), 'ms')}"
        if len(sys.argv) > 2: RULES = {k: v for k, v in RULES.items() if k in sys.argv[2:]}
    for part in ("valid-time", "valid-coins") if check else ("discovery",):
        print(f"\n===== {part}")
        for name, r in RULES.items():
            if r.get("main"): a, b, base = report_side(name, main_signals(part), part, r["main"]); stress_side(a, base); continue
            t = trigger(name, part); R.judge(name, t, r["col"], r["hold"], "finalists", part, r.get("trends", R.ALL), **{k: v for k, v in r.items() if k not in ("col", "hold", "trends")}); stress(t, r["hold"], part)
            if r["col"] == "v30": Z.table(part)
        if check: R.regress(sorted({"mr" if r.get("main") else r["col"] for r in RULES.values()}), part)
