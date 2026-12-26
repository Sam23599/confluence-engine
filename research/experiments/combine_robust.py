"""Main edition, step 7: do the finalists hang on one module, coin, year, a few weeks, rising prices or luck?

    python experiments/combine_robust.py table | luck | drift | extra

SWITCH    trend score: long at +30 or above, out and short at -30 or below, stop 5 ATR(1h)
SELECT    entries by the 20-day breakout or the deep pullback only; same stop, out when the score reaches the opposite 30
STEADY    SWITCH with half the position closed at 0.75 R (3.75 ATR)
"""
import sys
from combine_core import *
from combine_unions import by_module, versus
from combine_second_signal import block_boot
from combine_simplify import flip_of, place

X = dict(stop=5, trail=0, leave=30)
FIN = {"SWITCH": (["SCORE"], X), "SELECT": (["BO20", "DEEP"], X), "STEADY": (["SCORE"], dict(X, tp1=.75, f1=.5)), "SELECT steady": (["BO20", "DEEP"], dict(X, tp1=.75, f1=.5))}
yr = lambda t: pd.to_datetime(np.asarray(t), unit="ms").year
sh = lambda E: (lambda W: W.mean() / W.std() * np.sqrt(52))(weekly(E).sum(0))


def table():
    for nm, (m, p) in FIN.items():
        T, E, U = run(m, **p); o = ok(T); print(f"\n##### {nm}"); show(nm, T, E, U, log=False); print("   ", versus(T, E, 20, **p))
        s = lab.summary(o); print(f"    gross {s['gross']:+.3f} net {s['net']:+.3f} range [{s['lo']:+.3f},{s['hi']:+.3f}] cost {s['cost']:.3f} R; cost doubled {(2 * o.net - o.gross).mean():+.3f}; stop {100 * o.riskpct.median():.1f}% of price; hold median {o.hold_h.median():.0f}h mean {o.hold_h.mean():.0f}h")
        y = yr(o.t); print("    year   all   long  short |  R/coin-year", {int(k): (round(g.net.mean(), 2), round(g[g.dir == 1].net.mean(), 2), round(g[g.dir == -1].net.mean(), 2)) for k, g in o.groupby(y)})
        H_ = np.arange(HOURS); ye = pd.to_datetime(lab.START + H_ * H, unit="ms").year.to_numpy(); pool = E.sum(0); d = np.diff(np.concatenate([[0], pool]))
        print("    all coins, R by year", {int(k): round(float(d[ye == k].sum()), 0) for k in range(2020, 2025)}, "weekly Sharpe by year", {int(k): round(sh(np.cumsum(np.where(ye == k, np.diff(np.concatenate([np.zeros((10, 1)), E], axis=1), axis=1), 0), axis=1)[:, ye == k]), 2) for k in range(2020, 2025)})
        print("    coins", {k[:-4]: round(v, 2) for k, v in o.groupby("sym").net.mean().items()}, "| R/y by coin", {K["sym"][:-4]: round(E[i, -1] / ((T1 - K["b"]["t"][K["lo"]]) / (365.25 * 24 * H)), 0) for i, K in enumerate(coins())})
        lo_c = {lab.MAJORS[i][:-4]: (round(o[o.sym != lab.MAJORS[i]].net.mean(), 2), round(sh(np.delete(E, i, 0)), 2)) for i in range(10)}; ly = {int(k): round(o[y != k].net.mean(), 2) for k in range(2020, 2025)}
        print("    one coin left out (net, Sharpe)", lo_c, "\n    one year left out", ly)
        r = np.sort(o.net.to_numpy())[::-1]; w = o[o.net > 0]
        print(f"    winners cut at 10R {np.minimum(r, 10).mean():+.3f}; without best 1% of trades {r[len(r) // 100:].mean():+.3f}; best 5% of trades make {r[:len(r) // 20].sum() / r.sum():.0%} of the profit; longest losing run per coin (median) {int(np.median([max((lambda q: [len(list(g)) for k, g in __import__('itertools').groupby(q) if k] or [0])(list(x.net <= 0))) for _, x in o.sort_values('exit_i').groupby('sym')]))};"
              f" winners' result {w.net.mean():.2f} R against a best open profit of {w.mfe.mean():.2f} R")
        prev = o.sort_values(["sym", "i"]); same = (prev.sym == prev.sym.shift()) & (prev.why.shift() == "SL") & (prev.dir == prev.dir.shift()) & (prev.i - prev.exit_i.shift() <= 1)
        print(f"    re-entries straight after a stop: n={same.sum()} net {prev[same].net.mean():+.3f}; other entries n={(~same).sum()} net {prev[~same].net.mean():+.3f}")
        hrs = o[o.dir == 1]; print(f"    funding, longs at 0.01% per 8h: {(hrs.hold_h / 8 * .0001 / hrs.riskpct).mean():.3f} R per long trade; shorts receive about the same")


def luck(n=300):
    """Slide every coin's signals (and score) by one common random number of days: same count, mix and exits, no link to the market."""
    rng = np.random.default_rng(12); lags = rng.integers(30, 5 * 365 - 30, n) * 24
    for nm in ("SWITCH", "SELECT"):
        m, p = FIN[nm]; real = run(m, **p); rows = []
        base = {K["sym"]: (union(K, m)[0][K["lo"]:].copy(), K["S"][K["lo"]:].copy()) for K in coins()}
        for g in lags:
            sg = {}; lv = {}
            for K in coins():
                s, S = base[K["sym"]]; k = g % len(s); a = np.zeros(len(K["A"]), np.int8); a[K["lo"]:] = np.roll(s, k); z = np.zeros(len(K["A"])); z[K["lo"]:] = np.roll(S, k)
                sg[K["sym"]] = a; lv[K["sym"]] = np.where(z < -30, 1, np.where(z > 30, -1, 0)).astype(np.int8)
            T, E, _ = run(None, sigs=sg, **{**p, "leave": lambda K: lv[K["sym"]]}); o = ok(T); L, S_ = o[o.dir == 1].net.mean(), o[o.dir == -1].net.mean(); rows.append((o.net.mean(), L, S_, (L + S_) / 2, E.sum(0)[-1] / coin_years(), sh(E)))
        Z = np.array(rows); o = ok(real[0]); L, S_ = o[o.dir == 1].net.mean(), o[o.dir == -1].net.mean()
        for k, (lbl, v) in enumerate((("net", o.net.mean()), ("long", L), ("short", S_), ("long and short weighted equally", (L + S_) / 2), ("R a year", real[1].sum(0)[-1] / coin_years()), ("weekly Sharpe", sh(real[1])))):
            print(f"  {nm} {lbl:32s} real {v:+.3f}  slid: mean {Z[:, k].mean():+.3f}, 95% below {np.percentile(Z[:, k], 95):+.3f}, best {Z[:, k].max():+.3f}, as good in {(Z[:, k] >= v).mean():.3f}")


def drift():
    """Take each coin's average drift 2020-2024 out of its candles (Bitcoin's readings too), rebuild every signal, run again. A diagnostic only."""
    import combine_core as CC
    plain = lab.bars
    def flat(sym, tf="15m", where="discovery"):
        b = plain(sym, tf, where); k = b["t"] >= lab.START; t, lc = b["t"][k], np.log(b["c"][k]); mu = (lc[-1] - lc[0]) / (t[-1] - t[0])
        for x in "ohlc": b[x] = b[x] * np.exp(-mu * (b["t"] - t[0]))
        return b
    lab.bars = flat; CC._all.clear()
    for nm in ("SWITCH", "SELECT"):
        m, p = FIN[nm]; T, E, U = run(m, **p); show(f"{nm} (drift removed)", T, E, U, log=False); print("     ", versus(T, E, 10, **p))
    T, E, U = run(["BO20", "DEEP"], stop=3, trail=8); show("BO20+DEEP 3/8 (drift removed)", T, E, U, log=False)
    lab.bars = plain; CC._all.clear()


def extra():
    base = run(["SCORE"], **X)
    print("place in the range as the only reading, other lookbacks")
    for d in (5, 10, 14): show(f"place {d}d alone, flip, stop 5", *flip_of(lambda K: place(K, d * 24)), dict(rule="place", days=d, stop=5, z=30))
    p7 = flip_of(lambda K: place(K, 168)); print("  score minus 7-day place:", block_boot(base[1], p7[1]))
    print("score without the two Bitcoin readings")
    def nobtc(K):
        if "S6" not in K:
            clip = lambda x: np.nan_to_num(np.clip(x, -1, 1)); b = K["b"]; c = b["c"]; h4, d1 = lab.htf_pine(b, "4h"), lab.htf_pine(b, "1d"); at = lambda x: lab.atr(x["h"], x["l"], x["c"])
            with np.errstate(all="ignore"):
                r = [clip((c - lab.shift(c, 4)) / (4 * K["A"])), lab.up(clip(lab.macd_hist(h4["c"]) / at(h4) / .5), h4["map"]), lab.up(clip(lab.macd_hist(d1["c"]) / at(d1) / .5), d1["map"]),
                     lab.up(clip((lab.rsi(h4["c"]) - 50) / 25), h4["map"]), place(K, 24) / 100, place(K, 720) / 100]
            K["S6"] = 100 * np.mean([np.nan_to_num(x) for x in r], axis=0)
        return K["S6"]
    z = flip_of(nobtc); show("score without Bitcoin (6 readings), flip, stop 5", *z, dict(rule="score6", stop=5, z=30)); print("  eight minus six:", block_boot(base[1], z[1]))
    print("only fresh crossings of 30 open a trade (no re-entry while the score stays beyond 30)")
    sg = {K["sym"]: np.where((K["S"] >= 30) & (lab.shift(K["S"], 1) < 30), 1, np.where((K["S"] <= -30) & (lab.shift(K["S"], 1) > -30), -1, 0)).astype(np.int8) for K in coins()}
    show("SWITCH, fresh crossings only", *run(None, sigs=sg, **X), dict(rule="score cross", **X))
    print("a second unit when a breakout or pullback fires during a SWITCH trade (as a separate book with the same exit)")
    for m in ("BO20", "DEEP"):
        q = run([m], **X); T, E = pd.concat([base[0], q[0]], ignore_index=True), base[1] + q[1]
        show(f"SWITCH + one unit on {m}", T, E, base[2], dict(rule="add", add=m, **X)); print("      against SWITCH alone:", block_boot(E, base[1]))
    print("SELECT one hour late"); sg = {K["sym"]: lab.shift(union(K, ["BO20", "DEEP"])[0].astype(float), 1) for K in coins()}; sg = {k: np.nan_to_num(v).astype(np.int8) for k, v in sg.items()}
    show("SELECT, entries one hour late", *run(None, sigs=sg, **X), dict(rule="late 1h", **X))
    s = run(["BO20", "DEEP"], **X); print("SWITCH minus SELECT:", block_boot(base[1], s[1])); W = pd.DataFrame({"SWITCH": weekly(base[1]).sum(0), "SELECT": weekly(s[1]).sum(0), "place 7d": weekly(p7[1]).sum(0)}); print(W.corr().round(2).to_string())


if __name__ == "__main__":
    dict(table=table, luck=luck, drift=drift, extra=extra)[sys.argv[1]]()
