"""Main edition, step 8: last questions about the finalists (see combine_robust.py for their names).

    python experiments/combine_parts.py readings | exits | scalp

readings  does the score hang on one of its eight readings?      exits  is a simpler exit as good for the breakout and pullback
entries, and does a very wide trail help the switch?             scalp  does the fast-fall buy move together with the main edition?
"""
import sys
from combine_core import *
from combine_second_signal import block_boot
from combine_simplify import flip_of

X, BD = dict(stop=5, trail=0, leave=30), ["BO20", "DEEP"]
READ = ["move 4h", "macd 4h", "macd 1d", "rsi 4h", "btc move 24h", "btc trend 1h", "place 24h", "place 30d"]


def readings(K, btc):
    """The eight parts of candidates.score8 on the 1h chart, each -1..+1."""
    clip = lambda x: np.clip(x, -1, 1); b = K["b"]; c = b["c"]; h4, d1 = lab.htf_pine(b, "4h"), lab.htf_pine(b, "1d"); at = lambda x: lab.atr(x["h"], x["l"], x["c"])
    j = np.clip(np.searchsorted(btc["t"], b["t"], side="right") - 1, 0, len(btc["t"]) - 1); q = btc["c"]; e = lambda n: lab.ema(q, n)
    pl = lambda n: 2 * (c - lab.lowest(b["l"], n)) / (lab.highest(b["h"], n) - lab.lowest(b["l"], n)) - 1
    with np.errstate(all="ignore"):
        r = [clip((c - lab.shift(c, 4)) / (4 * K["A"])), lab.up(np.nan_to_num(clip(lab.macd_hist(h4["c"]) / at(h4) / .5)), h4["map"]), lab.up(np.nan_to_num(clip(lab.macd_hist(d1["c"]) / at(d1) / .5)), d1["map"]),
             lab.up(np.nan_to_num(clip((lab.rsi(h4["c"]) - 50) / 25)), h4["map"]), clip((q - lab.shift(q, 24)) / (2 * np.sqrt(24) * at(btc)))[j],
             ((np.sign(q - e(50)) + np.sign(e(20) - e(50)) + np.sign(q - e(200))) / 3)[j], clip(pl(24)), clip(pl(720))]
    return np.array([np.nan_to_num(x) for x in r])


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "readings":
        btc = lab.bars("BTCUSDT", "1h")
        for K in coins(): K["R"] = readings(K, btc)
        print("rebuilt score against candidates.score8, largest difference", max(float(np.abs(100 * K["R"].mean(0) - K["S"]).max()) for K in coins())); base = run(["SCORE"], **X)
        for k, nm in enumerate(READ):
            r = flip_of(lambda K: 100 * np.delete(K["R"], k, 0).mean(0)); show(f"SWITCH without {nm}", *r, dict(rule="score minus one", without=nm, stop=5, z=30)); print("      eight minus this:", block_boot(base[1], r[1]))
    if what == "exits":
        base = run(BD, **X)
        for nm, lv in (("7-day place reaches the other third", lambda K: np.where(K["p7"] < .35, 1, np.where(K["p7"] > .65, -1, 0)).astype(np.int8)),
                       ("4h trend fully against", lambda K: np.where(K["T4"] == -1, 1, np.where(K["T4"] == 1, -1, 0)).astype(np.int8))):
            r = run(BD, stop=5, trail=0, leave=lv); show(f"SELECT, out when {nm}", *r, dict(modules=BD, stop=5, leave=nm)); print("      score exit minus this:", block_boot(base[1], r[1]))
        sw = run(["SCORE"], **X); r = run(["SCORE"], **{**X, "trail": 14}); show("SWITCH plus trail 14", *r, dict(modules=["SCORE"], **{**X, "trail": 14})); print("      without the trail minus this:", block_boot(sw[1], r[1]))
    if what == "scalp":
        rows = []
        for s in lab.MAJORS:                                                     # candidates.fast_fall on 5m, counted in round one
            b = lab.bars(s, "5m"); ev, x, a = C.fast_fall(b, None); ev = ev[(ev.i >= lab.WARMUP["5m"]) & (b["t"][ev.i] >= lab.START)]
            t = lab.one_at_a_time(lab.simulate(b, ev, x, a)); rows.append(t[["sym", "t", "net", "why", "filled"]]); del b
        F = pd.concat(rows); F = F[F.filled & (F.why != "END")]; k = ((F.t - lab.START) // lab.WEEK).astype(int); nw = HOURS // 168
        f = np.bincount(k[k < nw], F.net[k < nw], nw); print(f"fast fall 5m n={len(F)} net {F.net.mean():+.3f}, R per year and coin {F.net.sum() / coin_years():.1f}")
        for nm, m in (("SWITCH", ["SCORE"]), ("SELECT", BD)):
            w = weekly(run(m, **X)[1]).sum(0)[:nw]; g = lambda x: x.mean() / x.std() * np.sqrt(52); fl = lambda x: fall(np.cumsum(x)); q = w.std() / f.std()
            print(f"{nm}: correlation of weekly results with fast fall {np.corrcoef(w, f)[0, 1]:+.2f} | weekly Sharpe: {nm} {g(w):.2f}, fast fall {g(f):.2f}, both at the same R {g(w + f):.2f}, both at equal weekly swings {g(w + q * f):.2f}"
                  f" | in the worst tenth of {nm} weeks fast fall makes {f[w <= np.quantile(w, .1)].mean():+.1f} R a week against {f.mean():+.1f} on average | R/fall {w.sum() / 5 / fl(w):.2f} -> {(w + f).sum() / 5 / fl(w + f):.2f}")
